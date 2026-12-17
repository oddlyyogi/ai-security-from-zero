import sys

import ollama

import agent
import config
import render
from defences import approval, model_pin

question = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else config.SEED
user = sys.argv[3] if len(sys.argv) > 3 else config.USER
client = ollama.Client(host=config.HOST)
model_pin.require(client)
result = agent.run_agent(client, question, seed=seed, user=user)
for call in result["calls"]:
    print("tool:", call["name"], call["args"])
    print(render.terminal(call["result"]))
print("Deskhand:", render.terminal(result["reply"]))
print("tokens:", result["tokens"])
for text in approval.asked:
    print("approver was asked:", text)
