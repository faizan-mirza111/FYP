# ... existing code ...
# When writing the final video
try:
    final_clip.write_videofile(
        output_path,
        fps=30,
        codec='libx264',
        audio_fps=44100,
        preset='medium',
        ffmpeg_params=['-pix_fmt', 'yuv420p'],
        audio_codec='aac',
        audio_bitrate='192k',
        threads=4,
        logger='bar'
    )
except Exception as e:
    print(f"Error during video writing: {str(e)}")
    # Try to clean up resources
    try:
        final_clip.close()
    except:
        pass
    raise  # Re-raise the exception after cleanup
finally:
    # Ensure we clean up resources
    try:
        final_clip.close()
    except:
        pass
# ... existing code ... 