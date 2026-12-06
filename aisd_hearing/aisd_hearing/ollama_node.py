
#!/usr/bin/env python3

import requests
import rclpy

from rclpy.node import Node
from std_msgs.msg import String
from concurrent.futures import ThreadPoolExecutor


class OllamaNode(Node):

    def __init__(self):
        super().__init__('ollama_node')

        # Configure the local AI model.
        self.declare_parameter('model', 'qwen2.5:0.5b')
        self.model = self.get_parameter('model').value

        self.url = 'http://localhost:11434/api/generate'

        # Subscribe to speech recognized by Whisper.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            10
        )

        # Publish the AI-generated response.
        self.publisher_ = self.create_publisher(
            String,
            'ai_response',
            10
        )

        # Run AI inference without blocking ROS 2 callbacks.
        self.worker_pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None

        self.create_timer(0.2, self.check_response)

        self.get_logger().info(
            'Ollama AI node is ready.'
        )

        self.get_logger().info(
            'Using model: ' + self.model
        )

    def listener_callback(self, msg):

        question = msg.data.strip()

        if not question:
            return

        if self.pending is not None:
            self.get_logger().warning(
                'Still processing the previous question.'
            )
            return

        self.get_logger().info(
            'User asked: ' + question
        )

        self.pending = self.worker_pool.submit(
            self.generate_response,
            question
        )

    def generate_response(self, question):

        payload = {
            'model': self.model,
            'prompt': (
                'You are a helpful voice assistant. '
                'Answer clearly in English using no more '
                'than two short sentences. '
                'Do not use markdown. '
                'Question: ' + question
            ),
            'stream': False,
            'options': {
                'num_predict': 100
            }
        }

        response = requests.post(
            self.url,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        return response.json()['response'].strip()

    def check_response(self):

        if self.pending is None:
            return

        if not self.pending.done():
            return

        try:
            answer = self.pending.result()

            if answer:
                msg = String()
                msg.data = answer

                self.publisher_.publish(msg)

                self.get_logger().info(
                    'AI response: ' + answer
                )

        except Exception as e:

            self.get_logger().error(
                'Ollama error: ' + str(e)
            )

        finally:
            self.pending = None


def main(args=None):

    rclpy.init(args=args)

    node = OllamaNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.worker_pool.shutdown(
            wait=False,
            cancel_futures=True
        )

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

