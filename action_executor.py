"""Opens apps and URLs based on keyword + clap count mappings.

Supports single actions or lists of actions per phrase+clap combo.
"""

import subprocess
import webbrowser


class ActionExecutor:
    def __init__(self, actions: dict):
        self.actions = actions

    def execute(self, keyword: str, clap_count: int) -> bool:
        """Look up and execute the action(s) for (keyword, clap_count).

        Supports both single action and list of actions:
          "1": { "type": "app", "target": "Terminal" }
          "2": [ { "type": "app", "target": "Opera" }, { "type": "url", "target": "..." } ]

        Returns True if at least one action was executed.
        """
        mapping = self.actions.get(keyword, {})
        action = mapping.get(str(clap_count))

        if action is None:
            print(f"[action] No mapping for '{keyword}' + {clap_count} clap(s)")
            return False

        # Normalize to a list
        actions = action if isinstance(action, list) else [action]

        for a in actions:
            target = a["target"]
            action_type = a["type"]

            if action_type == "app":
                print(f"[action] Opening app: {target}")
                subprocess.Popen(["open", "-a", target])
            elif action_type == "url":
                print(f"[action] Opening URL: {target}")
                webbrowser.open(target)
            else:
                print(f"[action] Unknown type: {action_type}")

        return True
