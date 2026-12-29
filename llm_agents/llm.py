import os

from pydantic import BaseModel
from typing import List, Optional
from openai import OpenAI
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])  # Credentials setup


class ChatLLM(BaseModel):
    model: str = 'gpt-5.6-terra'
    # Only sent when set, because reasoning models can reject a custom temperature
    temperature: Optional[float] = None

    def generate(self, prompt: str, stop: List[str] = None):
        options = {} if self.temperature is None else {"temperature": self.temperature}
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **options
        )
        text = response.choices[0].message.content
        # Cut here instead of sending `stop`, because some newer models don't support it
        for pattern in stop or []:
            text = text.split(pattern)[0]
        return text

if __name__ == '__main__':
    llm = ChatLLM()
    result = llm.generate(prompt='Who is the president of the USA?')
    print(result)
