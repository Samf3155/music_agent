# main2.py - CLI 交互式入口（支持多轮对话）
from app.graph import MusicSession


BANNER = """
╔══════════════════════════════════════════════════╗
║          🎵 智能音乐助手 CLI 🎵                  ║
║                                                  ║
║  输入问题开始对话，例如：                         ║
║    · 推荐几首周杰伦的歌                          ║
║    · 换一批                                      ║
║    · 再来几首类似的                              ║
║    · 写一首流行风格的曲子                        ║
║                                                  ║
║  输入 /reset  清空对话历史                       ║
║  输入 exit / quit / q 退出                       ║
╚══════════════════════════════════════════════════╝
"""


def main():
    session = MusicSession()
    print(BANNER)

    while True:
        try:
            query = input("\n🎤 请输入：").strip()
            if query.lower() in ("exit", "quit", "q"):
                print("\n👋 再见！")
                break
            if query.lower() == "/reset":
                session.reset()
                print("\n🔄 对话历史已清空")
                continue
            if not query:
                continue

            print("\n⏳ 模型思考中...\n")
            answer = session.chat(query)
            print(f"🎵 {answer}\n")
            print("─" * 50)

        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")


if __name__ == "__main__":
    main()