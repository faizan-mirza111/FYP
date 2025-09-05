const API_BASE_URL = 'http://localhost:5000';

export const uploadAndProcessVideo = async (videoFile) => {
  try {
    // Create form data
    const formData = new FormData();
    formData.append('video', videoFile);

    // Upload and process the video
    const response = await fetch(`${API_BASE_URL}/upload`, {
      method: 'POST',
      body: formData,
      credentials: 'include',  // Include credentials for CORS
      headers: {
        'Accept': 'application/json',
      },
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || 'Failed to process video');
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error processing video:', error);
    throw error;
  }
};

export const getProcessedVideo = async (filename) => {
  try {
    const response = await fetch(`${API_BASE_URL}/video/${filename}`, {
      method: 'GET',
      credentials: 'include',  // Include credentials for CORS
    });

    if (!response.ok) {
      if (response.headers.get('content-type')?.includes('application/json')) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to fetch video');
      }
      throw new Error('Failed to fetch video');
    }

    const blob = await response.blob();
    return URL.createObjectURL(blob);
  } catch (error) {
    console.error('Error fetching processed video:', error);
    throw error;
  }
}; 