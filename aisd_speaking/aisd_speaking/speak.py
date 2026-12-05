#!/usr/bin/env python3

import io

from gtts import gTTS
from pydub import AudioSegment
from pydub.playback import _play_with_ffplay
from aisd_msgs.srv import Speak

import rclpy
from rclpy.node import Node


class SpeakService(Node):

    def __init__(self):

        super().__init__('speak_service')

        # Create the ROS 2 speaking service.
        self.srv = self.create_service(
            Speak,
            'speak',
            self.speak_callback
        )

        self.get_logger().info("Speak service is ready.")

    def speak_callback(self, request, response):

        self.get_logger().info(
            "Speaking: " + request.words
        )

        try:

            # Create a temporary binary file in memory.
            with io.BytesIO() as f:

                # Convert the requested text into MP3 audio.
                gTTS(
                    text=request.words,
                    lang='en'
                ).write_to_fp(f)

                # Return the file pointer to the beginning.
                f.seek(0)

                # Decode the MP3 audio.
                song = AudioSegment.from_file(
                    f,
                    format="mp3"
                )

                # Play the audio through the speaker.
                _play_with_ffplay(song)

                # Return a successful response.
                response.response = "OK"

        except Exception as e:

            self.get_logger().error(str(e))
            response.response = "ERROR"

        return response


def main(args=None):

    rclpy.init(args=args)

    speak_service = SpeakService()

    try:
        rclpy.spin(speak_service)

    except KeyboardInterrupt:
        pass

    finally:
        speak_service.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
