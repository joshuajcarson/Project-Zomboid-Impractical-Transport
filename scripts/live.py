"""One command for a game that `python scripts/smoke_test.py play --keep` left running, so a probe needs no new boot.
  python scripts/live.py reload                   load scripts/smoke_bot.lua again after editing it
  python scripts/live.py bot <command> [args]     a bot command, e.g. bot smokestumble
  python scripts/live.py server <command> [args]  a harness server command, e.g. server settime 12
  python scripts/live.py chat "<command>"         an admin chat command, e.g. chat "/startrain" (Git Bash: set MSYS_NO_PATHCONV=1)
  python scripts/live.py go <place>               teleport to a place of scripts/test_places.json and count the ground around it
What a probe prints is in the newest client log (<RL repo>/.pzclient/Logs)."""
import re, sys, time
import game

command, *args = sys.argv[1:] or [""]
if command == "reload": game.load_bot()
elif command == "bot": print(game.bot(*args))
elif command == "server": print(game.server(*args))
elif command == "chat": print(game.chat(*args))
elif command == "go" and args and args[0] in game.PLACES:
    game.teleport(args[0]); before = len(game.log()); game.bot("smokescan", 25); time.sleep(2)
    p = game.pos(); print(f"{args[0]}: at {p['x']:.0f},{p['y']:.0f};", ", ".join(" ".join(s) for s in re.findall(r"SCAN (\S+) (n=\d+)", game.log()[before:])))
elif command == "go": sys.exit("places: " + ", ".join(game.PLACES))
else: print(__doc__)
