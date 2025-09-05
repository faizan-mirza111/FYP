import React, { useState } from 'react';

const [recognizedAction, setRecognizedAction] = useState(null);

const handleVideoUpload = async (file) => {
    try {
      setLoading(true);
      setError('Uploading video...');

      const formData = new FormData();
      formData.append('video', file);

      const response = await fetch('http://localhost:5000/upload', {
        method: 'POST',
        body: formData,
        mode: 'cors',
        headers: {
          'Accept': 'application/json'
        }
      });

      console.log('Upload response status:', response.status);
      
      const data = await response.json();
      
      if (response.ok && data.success) {
        setError('Processing video...');
        const videoUrl = `http://localhost:5000${data.video_url}?t=${Date.now()}`;
        setProcessedVideoUrl(videoUrl);
        setRecognizedAction(data.recognized_action || null);
        setError(null);
      } else {
        throw new Error(data.error || 'Upload failed');
      }

    } catch (err) {
      console.error('Upload error:', err);
      setError(`Error: ${err.message}`);
      setRecognizedAction(null);
    } finally {
      setLoading(false);
    }
  };

{processedVideoUrl && (
  <div className="video-preview">
    <h3>Processed Video (With Sound)</h3>
    <video 
      src={processedVideoUrl}
      controls 
      className="video-player"
      crossOrigin="anonymous"
      playsInline
      preload="auto"
      style={{ width: '100%', height: 'auto' }}
    />
    {recognizedAction && (
      <div className="recognized-action">
        <strong>Recognized Action:</strong> {recognizedAction}
      </div>
    )}
  </div>
)} 