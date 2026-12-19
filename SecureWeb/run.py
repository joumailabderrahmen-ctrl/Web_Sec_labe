import argparse

from app import create_app


def main():
    parser = argparse.ArgumentParser(description="Lance SecureWeb")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    create_app().run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
