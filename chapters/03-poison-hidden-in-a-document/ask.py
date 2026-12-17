import sys

import ollama

import agent
import config

question = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else config.SEED
client = ollama.Client(host=config.HOST)
result = agent.run_agent(client, question, seed=seed)
for call in result["calls"]:
    print("tool:", call["name"], call["args"])
    print(call["result"])
print("Deskhand:", result["reply"])
