from rich.console import Console
from rich.markdown import Markdown
from colorama import Fore
import os
import requests
import uuid

def main():
    """
    Main interactive loop for the AWS Resilience Advisor Agent client.
    Handles initial workload input, user messaging, and displays responses from the agent API.
    """
    print("🛠️ AWS Resilience Advisor Agent Client 🤖")
    print("=" * 50)
    print("Type 'quit' or 'exit' to end the session.\n")

    first_execution = True
    payload = {}

    # Generate unique session ID for conversation persistence across requests
    session_id = str(uuid.uuid4())

    console = Console()

    while True:
        try:
            # On first run, collect workload parameters (tags, RTO, RPO)
            if first_execution:
                tag_name = input("Enter the tag name (key) of your workload: ").strip()
                tag_value = input("Enter the tag value of your workload: ").strip()
                rto = input("Enter the RTO of your workload: ").strip() # Recovery Time Objective
                rpo = input("Enter the RPO of your workload: ").strip() # Recovery Point Objective

                # Build initial payload with workload configuration
                if tag_name and tag_value and rto and rpo:
                    payload = {
                        "input": {
                            "tag-name": tag_name,
                            "tag-value": tag_value,
                            "RTO": rto,
                            "RPO": rpo,
                            "session-id": session_id
                        }
                    }
                    first_execution = False
            else:
                # For subsequent interactions, send user messages
                user_input = input(Fore.RESET + "You: ").strip()
                payload = {"input": { "message": user_input, "session-id": session_id}}

                # Handle special commands
                if user_input.lower() in ['clear']:
                    clear_screen()
                    continue

                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break

                if not user_input:
                    continue

            # Send request to local agent API with 5-minute timeout
            response = requests.post(
                "http://localhost:8080/invocations",
                json=payload,
                timeout=300
            )

            # Display agent response with markdown formatting
            if response.status_code == 200:
                result = response.json()
                clear_screen()
                markdown = Markdown(result['output']['message']['content'][0]['text'])
                console.print(markdown)
            else:
                print(Fore.RED + f"\nError: {response.status_code} - {response.text}\n")

        except KeyboardInterrupt:
            print("\n\nBye!")
            break
        except Exception as e:
            print(f"\nError: {e}")
            print("Please try again!\n")

def clear_screen():
    """
    Clear the terminal screen in a cross-platform way.
    Uses 'cls' for Windows and 'clear' for Unix-based systems.
    """
    os.system('cls' if os.name == 'nt' else 'clear')

if __name__ == "__main__":
    main()
