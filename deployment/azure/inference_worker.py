"""One selected detector per recoverable process."""
from contextlib import redirect_stdout
import json
import logging
import sys

logging.basicConfig(level=logging.INFO)
protocol = sys.stdout


def send(message):
    protocol.write(json.dumps(message, allow_nan=False) + '\n')
    protocol.flush()


def main():
    try:
        with redirect_stdout(sys.stderr):
            from two_model_inference import load_model
            engine = load_model(sys.argv[1])
        send({'type': 'ready'})
    except Exception:
        logging.exception('Detector startup failed')
        send({'type': 'error'})
        return
    for line in sys.stdin:
        request = json.loads(line)
        try:
            with redirect_stdout(sys.stderr):
                result = engine.predict(request['path'])
            send({'type': 'result', 'id': request['id'], 'result': result})
        except Exception:
            logging.exception('Detector inference failed')
            send({'type': 'error', 'id': request.get('id')})
            return


if __name__ == '__main__':
    main()
