import subprocess
import numpy as np
import imageio_ffmpeg

from pathlib import Path

from config import AUDIO_SAMPLE_RATE


class AudioExtractor:

    def __init__(self):

        self.sample_rate = AUDIO_SAMPLE_RATE

        self.ffmpeg_path = (
            imageio_ffmpeg.get_ffmpeg_exe()
        )


    def extract_from_video(self, video_path):

        video_path = Path(video_path)

        if not video_path.is_file():

            raise FileNotFoundError(
                f"Video not found: {video_path}"
            )

        command = [

            self.ffmpeg_path,

            "-nostdin",

            "-hide_banner",

            "-loglevel", "error",

            "-i", str(video_path),

            "-map", "0:a:0",

            "-vn",

            "-ac", "1",

            "-ar", str(self.sample_rate),

            "-f", "f32le",

            "pipe:1"
        ]

        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False
        )

        if result.returncode != 0:

            raise RuntimeError(
                result.stderr.decode(
                    errors="replace"
                )
            )

        audio = np.frombuffer(
            result.stdout,
            dtype="<f4"
        ).copy()

        if audio.size == 0:

            raise RuntimeError(
                "No audio samples found"
            )

        print("Audio extracted successfully")

        return audio, self.sample_rate