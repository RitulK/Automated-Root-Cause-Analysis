"""
LLM integration module for LM Studio API interaction.
"""

import requests
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime


logger = logging.getLogger(__name__)


class LMStudioClient:
    """Client for communicating with LM Studio API."""

    def __init__(
        self,
        api_endpoint: str = "http://localhost:1234/v1/chat/completions",
        timeout: int = 300,
    ):
        """
        Initialize LM Studio client.

        Args:
            api_endpoint: URL of the LM Studio API endpoint
            timeout: Request timeout in seconds
        """
        self.api_endpoint = api_endpoint
        self.timeout = timeout
        self._check_connection()

    def _check_connection(self) -> bool:
        """Check if LM Studio is available."""
        try:
            response = requests.get(
                self.api_endpoint.replace("/v1/chat/completions", "/v1/models"),
                timeout=5
            )
            response.raise_for_status()
            logger.info("LM Studio connection successful")
            return True
        except requests.exceptions.ConnectionError:
            logger.warning(
                f"Could not connect to LM Studio at {self.api_endpoint}. "
                "Make sure LM Studio is running and accessible."
            )
            return False
        except Exception as e:
            logger.warning(f"LM Studio connection check failed: {e}")
            return False

    def analyze_battery_failure(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> Dict[str, Any]:
        """
        Send a battery analysis request to the LLM.

        Args:
            prompt: The analysis prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens in response

        Returns:
            Dictionary with analysis results
        """
        try:
            payload = {
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert battery diagnostics specialist with deep knowledge of BMS systems, electrochemistry, and failure analysis.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }

            logger.info(f"Sending request to LM Studio: {self.api_endpoint}")
            
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=self.timeout,
            )
            
            response.raise_for_status()
            
            result = response.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                analysis_text = result["choices"][0]["message"]["content"]
                
                return {
                    "success": True,
                    "analysis": analysis_text,
                    "model": result.get("model", "unknown"),
                    "usage": result.get("usage", {}),
                    "timestamp": datetime.now().isoformat(),
                }
            else:
                return {
                    "success": False,
                    "error": "No choices in response",
                    "timestamp": datetime.now().isoformat(),
                }

        except requests.exceptions.Timeout:
            logger.error("LM Studio request timed out")
            return {
                "success": False,
                "error": "Request timeout - LM Studio took too long to respond",
                "timestamp": datetime.now().isoformat(),
            }

        except requests.exceptions.ConnectionError:
            logger.error("Could not connect to LM Studio")
            return {
                "success": False,
                "error": "Could not connect to LM Studio. Is it running?",
                "timestamp": datetime.now().isoformat(),
            }

        except json.JSONDecodeError:
            logger.error("Invalid JSON response from LM Studio")
            return {
                "success": False,
                "error": "Invalid response from LM Studio",
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error during LM Studio request: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    def extract_structured_analysis(self, analysis_text: str) -> Dict[str, Any]:
        """
        Parse LLM response into structured format.

        Args:
            analysis_text: Raw analysis text from LLM

        Returns:
            Structured analysis dictionary
        """
        sections = {
            "root_cause": "",
            "contributing_factors": [],
            "failure_progression": "",
            "recommended_actions": [],
            "preventive_measures": [],
        }

        lines = analysis_text.split("\n")
        current_section = None

        for line in lines:
            line = line.strip()
            
            if not line:
                continue

            # Identify sections
            if "root cause" in line.lower():
                current_section = "root_cause"
            elif "contributing factor" in line.lower():
                current_section = "contributing_factors"
            elif "failure progression" in line.lower():
                current_section = "failure_progression"
            elif "recommended action" in line.lower():
                current_section = "recommended_actions"
            elif "preventive measure" in line.lower():
                current_section = "preventive_measures"
            else:
                # Add content to current section
                if current_section == "root_cause":
                    sections["root_cause"] += line + " "
                elif current_section == "contributing_factors":
                    if line.startswith(("-", "*", "•")):
                        sections["contributing_factors"].append(line[1:].strip())
                    elif line:
                        sections["contributing_factors"].append(line)
                elif current_section == "failure_progression":
                    sections["failure_progression"] += line + " "
                elif current_section == "recommended_actions":
                    if line.startswith(("-", "*", "•")):
                        sections["recommended_actions"].append(line[1:].strip())
                    elif line:
                        sections["recommended_actions"].append(line)
                elif current_section == "preventive_measures":
                    if line.startswith(("-", "*", "•")):
                        sections["preventive_measures"].append(line[1:].strip())
                    elif line:
                        sections["preventive_measures"].append(line)

        # Clean up text sections
        sections["root_cause"] = sections["root_cause"].strip()
        sections["failure_progression"] = sections["failure_progression"].strip()

        # Remove empty lists
        sections["contributing_factors"] = [
            f for f in sections["contributing_factors"] if f
        ]
        sections["recommended_actions"] = [
            f for f in sections["recommended_actions"] if f
        ]
        sections["preventive_measures"] = [
            f for f in sections["preventive_measures"] if f
        ]

        return sections


if __name__ == "__main__":
    # Test the LM Studio client
    client = LMStudioClient(api_endpoint="http://localhost:1234/v1/chat/completions")

    test_prompt = """Analyze these battery anomalies:
- Voltage spike to 4.35V
- Temperature spike to 52°C
- 3 overvoltage errors

What is the root cause?"""

    print("Sending test request to LM Studio...")
    result = client.analyze_battery_failure(test_prompt)

    print(f"\nSuccess: {result['success']}")
    if result['success']:
        print(f"Analysis:\n{result['analysis']}")
        
        # Try parsing
        structured = client.extract_structured_analysis(result['analysis'])
        print(f"\nStructured Analysis:")
        print(json.dumps(structured, indent=2))
    else:
        print(f"Error: {result['error']}")
