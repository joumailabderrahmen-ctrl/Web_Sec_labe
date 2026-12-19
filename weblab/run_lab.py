import argparse

from lab_portal import create_app


def main():
    parser = argparse.ArgumentParser(description="Lance l’interface Web indépendante du Lab")
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    create_app().run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
