from pathlib import Path

from graph import graph

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "graph.mmd"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(graph.get_graph().draw_mermaid(), encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()

