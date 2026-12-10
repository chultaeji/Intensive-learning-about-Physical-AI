from time import sleep
from picamera2 import Picamera2
from picamera2.encoders import H264Encoder
from picamera2.outputs import PyavOutput

camera = Picamera2()

try:
    # 동영상 촬영 설정
    config = camera.create_video_configuration(
        main={"size": (1280, 720), "format": "YUV420"},
        controls={"FrameRate": 30}
    )
    camera.configure(config)

    # H.264로 압축하고 MP4 파일로 저장
    encoder = H264Encoder(bitrate=5_000_000)
    output = PyavOutput("video_python_01.mp4")

    camera.start_recording(encoder, output)

    try:
        print("동영상 촬영 시작")
        sleep(10)
    finally:
        # 녹화 종료 및 파일 저장 마무리
        camera.stop_recording()

    print("저장 완료: video_python_01.mp4")

finally:
    camera.close()