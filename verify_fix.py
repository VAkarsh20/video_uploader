from tools.description_generator import DescriptionGenerator
from unittest.mock import MagicMock
import os

def test_prompt_injection():
    # Setup
    gen = DescriptionGenerator()
    topic = "Test Topic"
    srt_file = "test.srt"
    
    # Create a dummy srt file
    with open(srt_file, "w") as f:
        f.write("1\n00:00:00,000 --> 00:00:05,000\nThis is a test transcript.")
    
    # Mock get_most_recent_files to return something simple
    import utils
    utils.get_most_recent_files = MagicMock(return_value=[])
    
    # Generate prompt
    prompt = gen.generate_prompt(topic, srt_file)
    
    # Clean up
    os.remove(srt_file)
    
    # Verify
    if "Today's Date:" in prompt:
        print("SUCCESS: Prompt contains date context.")
        # Check if 2026 is in the date (since current year is 2026)
        if "2026" in prompt:
             print("SUCCESS: Year 2026 is present in the prompt.")
        else:
             print("FAILURE: Year 2026 is MISSING from the prompt.")
    else:
        print("FAILURE: Prompt DOES NOT contain date context.")

if __name__ == "__main__":
    test_prompt_injection()
