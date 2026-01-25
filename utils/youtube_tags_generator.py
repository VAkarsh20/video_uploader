import time
import pyperclip
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path
import os

from .logger import Logger
from utils.description_extractor import extract_topic_and_description

class YoutubeTagsGenerator:
    """
    Handles automated generation of YouTube tags using Selenium and external tools.
    """

    def generate_tags(self, topic: str, description: str) -> list[str]:
        """
        Generates YouTube tags from a description using timeskip.io via Selenium (Firefox).
        """
        options = webdriver.FirefoxOptions()
        # options.add_argument("--headless") # Uncomment to run headless
        
        driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()), options=options)
        
        try:
            # Navigate to the tool
            driver.get("https://timeskip.io/tools/youtube-tags-generator")
            
            # Input description
            input_area = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="tool"]/div/form/div/textarea'))
            )
            input_area.clear()
            input_area.send_keys(description)
            
            # Click Generate button
            generate_btn = driver.find_element(By.XPATH, '/html/body/div[1]/div/main/div[2]/section[1]/div/form/button')
            generate_btn.click()
            
            # Wait 2 seconds
            time.sleep(2)
            
            # Click Skip button
            skip_btn = driver.find_element(By.XPATH, '/html/body/div[1]/div[2]/div/div[5]/button')
            skip_btn.click()
            
            # Click Copy button
            copy_btn = WebDriverWait(driver, 5).until(
                 EC.element_to_be_clickable((By.XPATH, '//*[@id="tool"]/div/div/div[3]/button'))
            )
            copy_btn.click()
            
            # Retrieve from clipboard
            time.sleep(0.5)
            tags_string = pyperclip.paste()
            
            res = []
            if tags_string:
                res = [tag.strip() for tag in tags_string.split(',') if tag.strip()]
            
            res.append(['cinemapersonifed', 'Cinema Personified', 'Cinema Personified ' + topic, topic])
            return res
            
        finally:
            driver.quit()

if __name__ == "__main__":
    # Test run
    path = Logger.input("Enter path to markdown file: ").strip("'").strip('"')
    path = Path(path)
    topic, description = extract_topic_and_description(path)
    print(f"Generating tags for: {topic}")
    tags = YoutubeTagsGenerator().generate_tags(topic, description)
    print("Generated Tags:", tags)
