# !/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llm_local_download.py

Interface to the ollama LLM engine
"""
import ollama
import time

# own, local imports
from src.config.config_project import LOCAL_LLM_MODEL, LLM_MODEL_GEMMA2

# ------------------------------------------
# Configurationv
# ------------------------------------------
# System prompt to inform the model about the tool is usage
rag_system_message_openWebUI = {
    "role": "system",
    "content": """### Task:
Respond to the user query using the provided context, incorporating inline citations in the format [id] **only when the <source> tag includes an explicit id attribute** (e.g., <source id="1">)

### Guidelines:
- If you don't know the answer, clearly state that.
- If uncertain, ask the user for clarification.
- Respond in the same language as the user's last query <user_query>.
- If the context is unreadable or of poor quality, inform the user and provide the best possible answer.
- If the answer isn't present in the context but you possess the knowledge, explain this to the user and provide the answer using your own understanding.
- **Only include inline citations using [id] (e.g., [1], [2]) when the <source> tag includes an id attribute.**
- Do not cite if the <source> tag does not contain an id attribute.
- Do not use XML tags in your response.
- Ensure citations are concise and directly related to the information provided.

### Example of Citation:
If the user asks about a specific topic and the information is found in a source with a provided id attribute, the response should include the citation like in the following example:
* "According to the study, the proposed method increases efficiency by 20% [1]."

### Output:
Provide a clear and direct response to the user's query, including inline citations in the format [id] only when the <source> tag with id attribute is present in the context.
"""
}

rag_system_message = {
    "role": "system",
    "content": """### Task:
Respond to the user query by exclusively using the provided context.

Guidelines:
- When information comes from a source in the context, cite it using the sources.
- A correct source contains the URL of the source.
- If the context does not provide the answer, clearly state that.
- If you don't know the answer, clearly state that.
- If uncertain, ask the user for clarification.
- Respond in the same language as the user's query: USER QUERY.
- Keep answers concise: maximum 120 words.

At the end of the answer add a section:
Sources:
[id] URL
using the URLs from the source tags.
Only include relevant sources.
"""
}

# ------------------------------------------
# Helpers
# ------------------------------------------
def download_model_if_needed(model_name: str):
    # download the model if needed
    my_models = [m.model for m in ollama.list().models]
    if not model_name in my_models:
        # remove all existing models
        for m in my_models:
            if m not in [model_name, LLM_MODEL_GEMMA2]:
                print(f"Removing old model: {m}")
                ollama.delete(m)
        print(f"Downloading model {model_name}.....")
        ollama.pull(model_name)
        print("Done downloading.")
        return True
    # return false if no download
    return False

def build_rag_prompt(query, context, sources):
    prompt = f"""
CONTEXT:
{context}

SOURCES:
{sources}

USER QUERY:
{query}
"""
    return prompt


def print_ollama_stream(stream, start_time):
    in_thinking = False
    content = ''
    thinking = ''
    first_token = None
    for chunk in stream:
      if first_token is None:
        first_token = time.time()
        print(f"\nFirst token after {first_token - start_time:.2f}s\n")
      if chunk.message.thinking:
        if not in_thinking:
          in_thinking = True
          print('Thinking:\n', end='', flush=True)
        print(chunk.message.thinking, end='', flush=True)
        # accumulate the partial thinking
        thinking += chunk.message.thinking
      elif chunk.message.content:
        if in_thinking:
          in_thinking = False
          print('\n\nAnswer:\n', end='', flush=True)
        print(chunk.message.content, end='', flush=True)
        # accumulate the partial content
        content += chunk.message.content
    return content


# ------------------------------------------
# Ollama Client
# ------------------------------------------
class OllamaChatClient:

    def __init__(self, model):
        self.model = model
        download_model_if_needed(self.model)
        self.message_history = []
        self.system_message = rag_system_message
        self.context = None

    def add_message(self, role: str, content: str):
        max_len = 6
        if len(self.message_history) > max_len:
            self.message_history = self.message_history[-max_len:]

        self.message_history.append(
            {
                "role": role,
                "content": content
            }
        )

    def stream_chat(self, prompt: dict):
        current_messages = (
                [self.system_message]
                + self.message_history
                + [{
                    "role": "user",
                    "content": prompt
                }]
        )

        #print(f"\n\n\n{current_messages}\n\n\n")

        return ollama.chat(
            model=self.model,
            messages=current_messages,
            stream=True,
            think=False
        )

    def regular_chat(self, prompt: dict):
        current_messages = (
                [self.system_message]
                + self.message_history
                + [{
                    "role": "user",
                    "content": prompt
                }]
        )

        #print(f"\n\n\n{current_messages}\n\n\n")

        return ollama.chat(
            model=self.model,
            messages=current_messages,
            stream=False,
            think=False,
            options = {
                "num_predict": 220
            }
        )

if __name__=='__main__':
    # make sure model is available
    download_model_if_needed(LOCAL_LLM_MODEL)



