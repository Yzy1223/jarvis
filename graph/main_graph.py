"""
主工作流图 - 用 LangGraph 编排三层 Agent 的完整执行流程
状态机：意图识别 → 技能检索 → 方案确认 → Worker 执行 → Inspector 校验 → 满意度 → 经验提炼
"""
from typing import Any, Dict, List, Optional, TypedDict, Annotated
from enum import Enum
import operator
from loguru import logger

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from agents.layer1_orchestrator.intent_recognizer import IntentRecognizer
from agents.layer1_orchestrator.task_planner import TaskPlanner
from agents.layer2_workers import FrontendAgent, BackendAgent, DatabaseAgent, TestAgent
from agents.layer3_inspector import Inspector, Cortex, SkillForge, ReflectionEngine
from memory.experience_store import ExperienceStore
from memory.skill_store import SkillStore
from models.task import Task, TaskStatus
from protocols.a2a import get_bus


# ── 状态定义 ──────────────────────────────────────────────────
class JarvisState(TypedDict):
    """LangGraph 全局状态"""
    messages: Annotated[List[BaseMessage], add_messages]  # 对话历史
    user_input: str                                         # 当前用户输入
    intent: Dict[str, Any]                                  # 识别出的意图
    architecture: str                                       # 确认的技术架构
    task: Optional[Any]                                     # 当前 Task 对象
    skill: Optional[Any]                                    # 匹配到的 Skill
    experiences: List[Any]                                  # 检索到的经验
    execution_results: Dict[str, Any]                       # 执行结果
    satisfaction: str                                       # 用户满意度
    reflection_log: Optional[Any]                           # 反思日志
    next_action: str                                        # 下一步动作标识
    response: str                                           # 给用户的回复


# ── 节点函数 ──────────────────────────────────────────────────
def node_recognize_intent(state: JarvisState) -> JarvisState:
    """节点1：意图识别"""
    recognizer = IntentRecognizer()
    intent = recognizer.recognize(state["user_input"])
    logger.info(f"[Graph] 意图识别: {intent.get('task_title')}")
    return {**state, "intent": intent}


def node_retrieve_knowledge(state: JarvisState) -> JarvisState:
    """节点2：检索已有技能和经验"""
    intent = state["intent"]
    skill_store = SkillStore()
    exp_store = ExperienceStore()

    # 检索技能
    skills = skill_store.search(
        query=intent.get("task_description", ""),
        top_k=1,
        task_category=intent.get("task_category"),
    )
    skill = skills[0] if skills else None

    # 检索经验
    experiences = exp_store.search(
        query=intent.get("task_description", ""),
        top_k=2,
        task_category=intent.get("task_category"),
    )

    next_action = "use_skill" if skill else "recommend_arch"
    logger.info(f"[Graph] 知识检索: skill={'有' if skill else '无'} | 经验={len(experiences)}条")
    return {**state, "skill": skill, "experiences": experiences, "next_action": next_action}


def node_recommend_architecture(state: JarvisState) -> JarvisState:
    """节点3：推荐技术栈，生成确认消息"""
    planner = TaskPlanner()
    architecture = planner.recommend_architecture(state["intent"])

    intent = state["intent"]
    experiences = state.get("experiences", [])
    exp_hint = f"\n\n💡 参考经验：{experiences[0].success_pattern}" if experiences else ""

    response = (
        f"我理解你的需求：**{intent.get('task_title')}**\n\n"
        f"**功能范围：**\n" + "\n".join(f"- {s}" for s in intent.get("scope", [])) + "\n\n"
        f"**推荐技术栈：** {architecture}{exp_hint}\n\n"
        f"请确认方案，或告诉我需要调整的地方："
    )

    return {
        **state,
        "architecture": architecture,
        "response": response,
        "next_action": "wait_confirm",
        "messages": state["messages"] + [AIMessage(content=response)],
    }


def node_use_skill(state: JarvisState) -> JarvisState:
    """节点3b：有可用技能，直接提示用户"""
    skill = state["skill"]
    response = (
        f"我已有成熟的「{skill.name}」技能（成功率 {skill.success_rate:.0%}），可以直接开始。\n\n"
        f"**推荐架构：** {skill.recommended_architecture}\n\n"
        f"是否立即开始？（是/否，或告诉我需要调整的地方）"
    )
    return {
        **state,
        "architecture": skill.recommended_architecture,
        "response": response,
        "next_action": "wait_confirm",
        "messages": state["messages"] + [AIMessage(content=response)],
    }


def node_execute_workers(state: JarvisState) -> JarvisState:
    """节点4：执行 Worker 集群"""
    planner = TaskPlanner()
    inspector = Inspector()
    bus = get_bus()

    task = planner.plan(
        intent=state["intent"],
        confirmed_architecture=state["architecture"],
        skill=state.get("skill"),
    )

    worker_map = {
        "frontend-dev": FrontendAgent,
        "backend-dev": BackendAgent,
        "db-modeler": DatabaseAgent,
        "test-agent": TestAgent,
    }

    for subtask in task.subtasks:
        subtask.status = TaskStatus.IN_PROGRESS
        worker_cls = worker_map.get(subtask.assigned_agent)
        if not worker_cls:
            subtask.status = TaskStatus.FAILED
            continue

        worker = worker_cls()
        result = worker.execute_subtask(subtask)
        subtask.result = result

        # Inspector 校验
        messages = bus.consume("Inspector")
        for msg in messages:
            validation = inspector.validate_message(msg)
            if not validation.passed and subtask.retry_count < 3:
                subtask.retry_count += 1
                result = worker.execute_subtask(subtask)
                subtask.result = result

        subtask.status = TaskStatus.COMPLETED

    logger.info(f"[Graph] Worker 执行完成: {len(task.subtasks)} 个子任务")
    return {**state, "task": task, "next_action": "inspect"}


def node_inspect_and_integrate(state: JarvisState) -> JarvisState:
    """节点5：Inspector 整体校验 + 整合结果"""
    inspector = Inspector()
    task = state["task"]

    all_passed, errors = inspector.validate_task(task)

    if all_passed:
        task.status = TaskStatus.COMPLETED
        integrated = inspector.integrate_results(task)
        task.final_result = integrated
        satisfaction_msg = inspector.ask_satisfaction(task)
        return {
            **state,
            "task": task,
            "response": satisfaction_msg,
            "next_action": "wait_satisfaction",
            "messages": state["messages"] + [AIMessage(content=satisfaction_msg)],
        }
    else:
        error_msg = "任务执行遇到问题：\n" + "\n".join(f"- {e}" for e in errors)
        return {
            **state,
            "task": task,
            "response": error_msg,
            "next_action": "reflect_deep",
            "messages": state["messages"] + [AIMessage(content=error_msg)],
        }


def node_light_reflection(state: JarvisState) -> JarvisState:
    """节点6a：轻量反思（每次任务结束自动触发）"""
    engine = ReflectionEngine()
    task = state.get("task")
    if task:
        log = engine.reflect(task, reflection_type="light")
        logger.info(f"[Graph] 轻量反思完成: {log.log_id}")
        return {**state, "reflection_log": log}
    return state


def node_distill_experience(state: JarvisState) -> JarvisState:
    """节点7a：用户满意 → Cortex 提炼经验"""
    cortex = Cortex()
    skill_forge = SkillForge()
    task = state.get("task")

    if task:
        conv_history = [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in state.get("messages", [])
        ]
        experience = cortex.distill_experience(task, conv_history)
        skill_forge.record_experience_usage(experience.experience_id)

        response = (
            f"太好了！本次经验已记录，系统会越来越了解你的偏好。\n"
            f"经验 ID：{experience.experience_id}"
        )
        return {
            **state,
            "response": response,
            "messages": state["messages"] + [AIMessage(content=response)],
        }
    return state


def node_deep_reflection(state: JarvisState) -> JarvisState:
    """节点7b：用户不满意 → 深度反思"""
    engine = ReflectionEngine()
    task = state.get("task")

    if task:
        conv_history = [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in state.get("messages", [])
        ]
        log = engine.reflect(task, reflection_type="deep", conversation_history=conv_history)

        response = (
            f"收到，我来分析问题所在：\n\n"
            f"**根本原因：** {log.root_cause}\n"
            f"**目标偏差：** {log.goal_gap}\n"
            f"**改进方向：** {log.lesson}\n\n"
            f"请告诉我具体哪里不满意，我来重新调整。"
        )
        return {
            **state,
            "reflection_log": log,
            "response": response,
            "messages": state["messages"] + [AIMessage(content=response)],
        }
    return state


# ── 路由函数 ──────────────────────────────────────────────────
def route_after_knowledge(state: JarvisState) -> str:
    return "use_skill" if state.get("skill") else "recommend_arch"


def route_after_inspect(state: JarvisState) -> str:
    return state.get("next_action", "light_reflect")


def route_after_satisfaction(state: JarvisState) -> str:
    satisfaction = state.get("satisfaction", "")
    satisfied = any(kw in satisfaction for kw in ["满意", "好", "不错", "可以", "ok", "OK"])
    return "distill_experience" if satisfied else "deep_reflection"


# ── 构建图 ────────────────────────────────────────────────────
def build_main_graph() -> StateGraph:
    graph = StateGraph(JarvisState)

    # 添加节点
    graph.add_node("recognize_intent", node_recognize_intent)
    graph.add_node("retrieve_knowledge", node_retrieve_knowledge)
    graph.add_node("recommend_arch", node_recommend_architecture)
    graph.add_node("use_skill", node_use_skill)
    graph.add_node("execute_workers", node_execute_workers)
    graph.add_node("inspect_integrate", node_inspect_and_integrate)
    graph.add_node("light_reflect", node_light_reflection)
    graph.add_node("distill_experience", node_distill_experience)
    graph.add_node("deep_reflection", node_deep_reflection)

    # 设置入口
    graph.set_entry_point("recognize_intent")

    # 添加边
    graph.add_edge("recognize_intent", "retrieve_knowledge")
    graph.add_conditional_edges(
        "retrieve_knowledge",
        route_after_knowledge,
        {"use_skill": "use_skill", "recommend_arch": "recommend_arch"},
    )
    graph.add_edge("recommend_arch", "execute_workers")
    graph.add_edge("use_skill", "execute_workers")
    graph.add_edge("execute_workers", "inspect_integrate")
    graph.add_conditional_edges(
        "inspect_integrate",
        route_after_inspect,
        {
            "wait_satisfaction": "light_reflect",
            "reflect_deep": "deep_reflection",
        },
    )
    graph.add_edge("light_reflect", END)
    graph.add_conditional_edges(
        "light_reflect",
        route_after_satisfaction,
        {
            "distill_experience": "distill_experience",
            "deep_reflection": "deep_reflection",
        },
    )
    graph.add_edge("distill_experience", END)
    graph.add_edge("deep_reflection", END)

    return graph.compile()


# 全局编译好的图实例
jarvis_graph = build_main_graph()
