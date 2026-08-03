import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure the project root is in sys.path
repo_root = Path(__file__).resolve().parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from tools.email_description_uploader import EmailDescriptionUploader

def test_email_description_with_string_path():
    """
    Verifies that email_description handles a string path correctly
    by converting it to a Path object.
    """
    uploader = EmailDescriptionUploader()
    
    # Create a dummy file
    test_file = Path("test_description.md")
    test_file.write_text("Test content", encoding="utf-8")
    
    try:
        # Mock get_config and smtplib.SMTP to avoid real side effects
        with patch.object(EmailDescriptionUploader, 'get_config') as mock_config:
            mock_config.return_value = {
                "host": "localhost",
                "port": 587,
                "user_name": "test@example.com",
                "credential": "password"
            }
            
            with patch('smtplib.SMTP') as mock_smtp:
                # We pass a STRING path here, which was the cause of the failure
                result = uploader.email_description(file_path=str(test_file))
                
                assert result == 0, f"Expected success (0), got {result}"
                print("SUCCESS: email_description handled string path without error.")
                
    except AttributeError as e:
        if "'str' object has no attribute 'exists'" in str(e):
            print("FAILURE: email_description failed with the expected AttributeError.")
        else:
            print(f"FAILURE: An unexpected AttributeError occurred: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"FAILURE: An unexpected error occurred: {e}")
        sys.exit(1)
    finally:
        if test_file.exists():
            test_file.unlink()

if __name__ == "__main__":
    test_email_description_with_string_path()
