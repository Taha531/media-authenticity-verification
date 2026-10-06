from app.media import detect_media_type

def test_image_video_audio_and_unknown():
    assert detect_media_type("a.JPG") == "image"
    assert detect_media_type("clip.mp4") == "video"
    assert detect_media_type("voice.wav") == "audio"
    assert detect_media_type("notes.txt") is None
    assert detect_media_type("noext") is None
