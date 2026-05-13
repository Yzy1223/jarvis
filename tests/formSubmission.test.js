const { render, fireEvent } = require('@testing-library/react');
const axios = require('axios');
const FormComponent = require('../src/components/FormComponent');

jest.mock('axios');

describe('Form Submission Tests', () => {
  test('should submit form and save data to database', async () => {
    // Mock API response
    axios.post.mockResolvedValue({ data: { success: true } });

    // Render the form component
    const { getByLabelText, getByText } = render(<FormComponent />);

    // Fill out the form
    fireEvent.change(getByLabelText('Student Name'), { target: { value: 'John Doe' } });
    fireEvent.change(getByLabelText('Score'), { target: { value: '95' } });

    // Submit the form
    fireEvent.click(getByText('Submit'));

    // Assert that the API was called with correct data
    expect(axios.post).toHaveBeenCalledWith('/api/saveScore', {
      name: 'John Doe',
      score: 95
    });

    // Assert that the success message is displayed
    await expect(getByText('Data saved successfully')).toBeTruthy();
  });
});