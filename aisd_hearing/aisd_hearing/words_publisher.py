#!/usr/bin/env python3

from std_msgs.msg import String
import rclpy
from rclpy.node import Node

import wave
import whisper


class WordsPublisher(Node):

    def __init__(self):
        super().__init__('words_publisher')

        # Publish recognized speech as text.
        self.publisher_ = self.create_publisher(
            String, 'words', 10
        )

        # Subscribe to recorded audio file paths.
        self.subscription = self.create_subscription(
            String,
            'recording',
            self.listener_callback,
            10
        )

        self.get_logger().info("Loading Whisper model...")

        self.model = whisper.load_model("base")

        self.get_logger().info("Whisper is ready.")

    def listener_callback(self, msg):

        self.get_logger().info(
            'Whisper is analysing: "%s"' % msg.data
        )

        try:
            with wave.open(msg.data, 'rb') as audio_file:
                fs = audio_file.getframerate()

            # Convert recorded audio into text.
            text = String()
            text.data = self.mystt(fs, msg.data)

            self.get_logger().info(
                'I heard: "%s"' % text.data
            )

            # Publish recognized speech.
            if text.data:
                self.publisher_.publish(text)

        except Exception as e:
            self.get_logger().error(
                "Transcription failed: " + str(e)
            )

    def mystt(self, fs, audio):

        transcription = self.model.transcribe(
            audio,
            fp16=False,
            language='English'
        )

        self.get_logger().info(
            'Transcribe result: "%s"'
            % transcription['text']
        )

        return transcription['text'].strip()


def main(args=None):

    rclpy.init(args=args)

    words_publisher = WordsPublisher()

    try:
        rclpy.spin(words_publisher)

    except KeyboardInterrupt:
        pass

    finally:
        words_publisher.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
