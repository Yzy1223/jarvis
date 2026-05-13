"""
World Model - Agent 对当前系统世界状态的内部认知模型
维护：项目结构、模块依赖、文件影响图、系统运行状态、用户偏好
"""
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime
from loguru import logger


@dataclass
class ServiceStatus:
    name: str
    status: str  # "running" | "stopped" | "disconnected" | "unknown"
    last_checked: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ModuleDependency:
    module: str
    depends_on: List[str] = field(default_factory=list)


@dataclass
class FileImpact:
    file: str
    affects: List[str] = field(default_factory=list)


class WorldModel:
    """
    系统世界模型。
    所有 Agent 在执行动作前必须先读取 WorldModel，
    检查依赖关系、影响范围和用户约束。
    """

    _instance: Optional["WorldModel"] = None  # 单例

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # a. 项目结构
        self.project_structure: Dict[str, Any] = {}

        # b. 模块依赖关系
        self.dependencies: List[ModuleDependency] = []

        # c. 文件影响图
        self.file_impacts: List[FileImpact] = []

        # d. 系统运行状态
        self.service_statuses: List[ServiceStatus] = []

        # e. 用户偏好
        self.user_preferences: Dict[str, Any] = {}

        # 风险点记录
        self.risk_points: List[str] = []

        # 最后更新时间
        self.last_updated: str = datetime.utcnow().isoformat()

        logger.info("WorldModel 初始化完成")

    def refresh(self) -> None:
        """刷新世界模型（执行动作前调用）"""
        self.last_updated = datetime.utcnow().isoformat()
        logger.debug("WorldModel 已刷新")

    # ── 项目结构 ──────────────────────────────────────────────
    def update_project_structure(self, structure: Dict[str, Any]) -> None:
        self.project_structure = structure
        self._mark_updated("project_structure")

    def get_project_structure(self) -> Dict[str, Any]:
        return self.project_structure

    # ── 模块依赖 ──────────────────────────────────────────────
    def add_dependency(self, module: str, depends_on: List[str]) -> None:
        existing = next((d for d in self.dependencies if d.module == module), None)
        if existing:
            existing.depends_on = depends_on
        else:
            self.dependencies.append(ModuleDependency(module=module, depends_on=depends_on))
        self._mark_updated("dependencies")

    def get_dependencies(self, module: str) -> List[str]:
        dep = next((d for d in self.dependencies if d.module == module), None)
        return dep.depends_on if dep else []

    # ── 文件影响图 ────────────────────────────────────────────
    def add_file_impact(self, file: str, affects: List[str]) -> None:
        existing = next((f for f in self.file_impacts if f.file == file), None)
        if existing:
            existing.affects = affects
        else:
            self.file_impacts.append(FileImpact(file=file, affects=affects))
        self._mark_updated("file_impacts")

    def get_file_impacts(self, file: str) -> List[str]:
        impact = next((f for f in self.file_impacts if f.file == file), None)
        return impact.affects if impact else []

    # ── 服务状态 ──────────────────────────────────────────────
    def update_service_status(self, name: str, status: str) -> None:
        existing = next((s for s in self.service_statuses if s.name == name), None)
        if existing:
            existing.status = status
            existing.last_checked = datetime.utcnow().isoformat()
        else:
            self.service_statuses.append(ServiceStatus(name=name, status=status))
        self._mark_updated("service_statuses")

    def get_service_status(self, name: str) -> str:
        svc = next((s for s in self.service_statuses if s.name == name), None)
        return svc.status if svc else "unknown"

    # ── 用户偏好 ──────────────────────────────────────────────
    def update_preference(self, key: str, value: Any) -> None:
        self.user_preferences[key] = value
        self._mark_updated("user_preferences")

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self.user_preferences.get(key, default)

    # ── 风险点 ────────────────────────────────────────────────
    def add_risk(self, risk: str) -> None:
        if risk not in self.risk_points:
            self.risk_points.append(risk)
        self._mark_updated("risk_points")

    def clear_risks(self) -> None:
        self.risk_points.clear()

    # ── 序列化 ────────────────────────────────────────────────
    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_structure": self.project_structure,
            "dependencies": [
                {"module": d.module, "depends_on": d.depends_on}
                for d in self.dependencies
            ],
            "file_impacts": [
                {"file": f.file, "affects": f.affects}
                for f in self.file_impacts
            ],
            "service_statuses": [
                {"name": s.name, "status": s.status, "last_checked": s.last_checked}
                for s in self.service_statuses
            ],
            "user_preferences": self.user_preferences,
            "risk_points": self.risk_points,
            "last_updated": self.last_updated,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def _mark_updated(self, section: str) -> None:
        self.last_updated = datetime.utcnow().isoformat()
        logger.debug(f"WorldModel 更新: {section}")
