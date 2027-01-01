import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("DASHSCOPE_API_KEY")
if not api_key:
    raise RuntimeError("没有读取到 DASHSCOPE_API_KEY，请检查 .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

response = client.embeddings.create(
    model="text-embedding-v3",
    input=[
        "图书馆周末几点开门？",
        "图书馆周一至周五 8:00–22:00 开放，周末 9:00–18:00 开放。",
        "机房周一至周五 9:00–21:00 开放，周末不开放。",
    ],
    dimensions=1024,
)

print("返回数量：", len(response.data))
print("向量维度：", len(response.data[0].embedding))
print("前三个数：", response.data[0].embedding[:3])