import sys
import smtplib
from email.message import EmailMessage
from pathlib import Path
import yaml

try:
    from utils import Logger, get_most_recent_files
except ImportError:
    repo_root = Path(__file__).resolve().parents[1]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from utils import Logger, get_most_recent_files


class EmailDescriptionUploader:
    """
    Handles the configuration and sending of video descriptions via email.
    """

    def __init__(self, login_path: str = "login_details.yml"):
        self.login_path = Path(login_path)

    def email_description(self, file_path: Path | None = None) -> int:
        """
        Orchestrates the metadata discovery and email delivery.
        """
        Logger(log_file_path="automation.log")

        if not file_path:
            # Check for most recent file first
            recent_description = get_most_recent_files("shorts_descriptions", n=1)
            if recent_description:
                recent_file = Path(recent_description[0])
                confirm = Logger.input(
                    f"Use the most recent description file?\n  '{recent_file.name}' (y/n): "
                )
                if confirm.lower() == "y":
                    file_path = recent_file
                else:
                    user_input = (
                        Logger.input(
                            "Enter the path to the description file (or 'q' to quit): "
                        )
                        .strip()
                        .strip("'")
                        .strip('"')
                    )
                    if user_input.lower() in ["q", "quit", ""]:
                        Logger.info("Exiting workflow.")
                        return 0
                    file_path = Path(user_input)
            else:
                user_input = (
                    Logger.input(
                        "Enter the path to the description file (or 'q' to quit): "
                    )
                    .strip()
                    .strip("'")
                    .strip('"')
                )
                if user_input.lower() in ["q", "quit", ""]:
                    Logger.info("Exiting workflow.")
                    return 0
                file_path = Path(user_input)
        else:
            # Ensure it's a Path object if passed from outside
            file_path = Path(file_path)

        # 2. Execute with unified error handling
        try:
            config = self.get_config()
            self.send_description_to_email(file_path, config)
            return 0
        except Exception as e:
            error_msg = f"Email Operation failed: {e}"
            Logger.error(error_msg)
            print(error_msg, file=sys.stderr)
            return 1

    def get_config(self) -> dict:
        """Load and validate configuration from YAML."""
        if not self.login_path.exists():
            raise FileNotFoundError(f"Missing login file: {self.login_path}")

        with open(self.login_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            conf = data.get("gmail", {})

        # Define required keys and their display names
        required = {
            "host": "host",
            "port": "port",
            "user_name": "username",
            "credential": "password",
        }

        missing = [display for key, display in required.items() if not conf.get(key)]
        if missing:
            raise ValueError(
                f"Missing fields in {self.login_path}: {', '.join(missing)}"
            )

        return conf

    def send_description_to_email(self, path: Path, conf: dict) -> None:
        """Send video description using provided configuration dictionary."""
        Logger.phase("Email Description")

        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        body = path.read_text(encoding="utf-8")

        msg = EmailMessage()
        msg["From"] = conf["user_name"]
        msg["To"] = conf["user_name"]
        msg["Subject"] = f"Video Description: {path.name}".strip(".md")

        # 1. Set the plain text content
        msg.set_content(body)

        # 2. Add an HTML version to prevent "From " escaping and preserve emojis/formatting
        html_body = body.replace("\n", "<br>")
        msg.add_alternative(
            f"""
        <html>
          <body>
            <div style="font-family: sans-serif; line-height: 1.5;">
                {html_body}
            </div>
          </body>
        </html>
        """,
            subtype="html",
        )

        Logger.info(
            f"Connecting to SMTP {conf['host']}:{conf['port']} as {conf['user_name']}"
        )

        with smtplib.SMTP(conf["host"], int(conf["port"])) as smtp:
            smtp.starttls()
            smtp.login(conf["user_name"], conf["credential"])
            smtp.send_message(msg)

        Logger.success(f"Email sent to {conf['user_name']}")


if __name__ == "__main__":
    uploader = EmailDescriptionUploader()
    try:
        sys.exit(uploader.email_description())
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(1)
