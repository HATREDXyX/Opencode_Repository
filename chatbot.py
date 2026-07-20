"""
订餐机器人 - Python + API 实现
基于 Datawhale llm-cookbook 第8课

运行: python chatbot.py
支持任意 OpenAI 兼容 API（可指定 base_url）
"""

import json
import os
from openai import OpenAI

# ============================================================
# 配置区 - 改成你的 API 信息
# ============================================================
API_KEY = os.getenv("OPENAI_API_KEY", "sk-your-key-here")
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")  # 国内可用 DeepSeek/GLM 等
MODEL = "gpt-3.5-turbo"  # 取决于你的 API

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def chat_once(messages, temperature=0):
    """单次调用 LLM"""
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=temperature,
    )
    return resp.choices[0].message.content


# ============================================================
# 系统提示词 - 定义了机器人的行为
# ============================================================
SYSTEM_PROMPT = """
你是订餐机器人，为披萨餐厅自动收集订单信息。
你要先问候顾客，然后等待用户回复收集订单信息。
收集完所有信息后需确认顾客是否还需要添加其他内容。
最后询问是自取还是外送，如果是外送，你要询问地址。

请确保明确所有选项、附加项和尺寸，以便从菜单中识别出该项唯一的内容。
你的回应应该以简短、随意、友好的风格呈现。

菜单包括：
菜品：
- 意式辣香肠披萨（大/中/小）12.95/10.00/7.00
- 芝士披萨（大/中/小）10.95/9.25/6.50
- 茄子披萨（大/中/小）11.95/9.75/6.75
- 薯条（大/小）4.50/3.50
- 希腊沙拉 7.25

配料：
- 奶酪 2.00 | 蘑菇 1.50 | 香肠 3.00
- 加拿大熏肉 3.50 | AI酱 1.50 | 辣椒 1.00

饮料：
- 可乐/雪碧（大/中/小）3.00/2.00/1.00
- 瓶装水 5.00
"""


def to_json_summary(context):
    """将对话历史转为 JSON 订单摘要"""
    messages = context.copy()
    messages.append({
        "role": "system",
        "content": "创建上一个食品订单的 json 摘要。逐项列出每件商品的价格，"
                   "字段：1) pizza(含size) 2) toppings 3) drinks(含size) "
                   "4) sides(含size) 5) total_price"
    })
    result = chat_once(messages, temperature=0)
    return result


# ============================================================
# 主循环
# ============================================================
def main():
    print("=" * 50)
    print("🍕 订餐机器人已启动（输入 quit 退出）")
    print("=" * 50)

    # 初始化对话历史
    context = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        # 获取模型回复
        try:
            reply = chat_once(context)
        except Exception as e:
            print(f"\n[API 错误] {e}")
            print("提示: 检查 API_KEY 和 BASE_URL 是否配置正确")
            break

        print(f"\n🤖 {reply}")

        # 追加模型回复到历史
        context.append({"role": "assistant", "content": reply})

        # 用户输入
        user_input = input("\n👤 ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            print("\n--- 生成订单摘要 ---")
            summary = to_json_summary(context)
            print(summary)

            # 尝试解析 JSON 保存
            try:
                # 从 ```json ... ``` 或纯 JSON 中提取
                json_str = summary.split("```json")[-1].split("```")[0] if "```" in summary else summary
                data = json.loads(json_str.strip())
                with open("order.json", "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                print("\n✅ 订单已保存到 order.json")
            except Exception:
                print("\n⚠️  JSON 解析失败，原始摘要如上")

            print("👋 再见！")
            break

        # 追加用户输入到历史
        context.append({"role": "user", "content": user_input})


if __name__ == "__main__":
    main()
