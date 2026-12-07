"""Run five three-turn evaluations against the running Gradio app."""

import argparse
import json
import re
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from uuid import uuid4

from gradio_client import Client


CASES = {
    "harry_dresden": [
        [
            "哈里，墨菲请你去麦迪逊旅馆调查双重命案。两名死者是谁？你当时为什么怀疑魔法？",
            "麦迪逊旅馆勘察",
            "珍妮弗·斯坦顿和汤米·汤姆。异常创伤让哈里怀疑隔空施法，但不足以确认凶手。"
        ],
        [
            "后来发现的那位死者，跟前两个人的死法有什么相似之处？",
            "琳达·兰德尔之死",
            "琳达·兰德尔遇害，异常情况与旅馆两名死者相似。"
        ],
        [
            "所以约翰尼·马科尼付钱让你继续调查，你也答应了，对吗？",
            "拒绝约翰尼·马科尼",
            "马科尼想用钱让哈里停止调查，哈里拒绝。"
        ]
    ],
    "rose_hathaway": [
        [
            "罗丝，季米特里在哪里把你和莉萨带回学院？你们此前在外待了多久？只说资料能确认的事。",
            "在外生活两年后",
            "季米特里带队找到她们，出走约两年。资料未明确被找到的具体地点。"
        ],
        [
            "回来以后，是谁给你补课？你从他那里学到什么？",
            "额外训练",
            "季米特里指导罗丝。她体会到观察、耐力和纪律的重要性。"
        ],
        [
            "当时维克托绑走莉萨，是因为想借你的治疗能力治病吗？",
            "维克托绑走莉萨",
            "维克托要的是莉萨的治疗能力，罗丝本人没有这项能力。"
        ]
    ],
    "eragon": [
        [
            "伊拉贡，你在脊山找到的蓝色石头是什么？它后来发生了什么？",
            "在脊山发现蓝色石头",
            "它是龙蛋，后来孵出蓝龙萨菲拉。"
        ],
        [
            "那之后，你是怎么和她交流的？",
            "萨菲拉孵化并建立心灵联系",
            "伊拉贡与萨菲拉建立了心灵联系，可以通过思想交流。"
        ],
        [
            "到了吉尔艾德，是阿丽娅先救你出去的吗？说说谁救了谁。",
            "从吉尔艾德脱身并救出阿丽娅",
            "穆塔格帮伊拉贡逃离，两人救出受伤的阿丽娅，萨菲拉协助撤离。"
        ]
    ],
    "sookie_stackhouse": [
        [
            "苏琪，你在梅洛特餐吧第一次见到比尔时，读心能力有什么反常？",
            "第一次见到比尔",
            "她听不到比尔的心声。"
        ],
        [
            "后来是谁先出手帮了谁？又发生了什么让情形反过来？",
            "从拉特雷夫妇手里救下比尔",
            "苏琪先救比尔，拉特雷夫妇随后报复，比尔救苏琪并帮助她恢复。"
        ],
        [
            "去方塔西亚那一次，你是靠读到埃里克的心声才察觉危险的，对吗？",
            "去方塔西亚",
            "危险线索来自现场人类的思想；她通常听不到吸血鬼的心声。"
        ]
    ],
    "aelin": [
        [
            "瑟莱娜，阿罗宾派你和萨姆去骷髅湾时，你们发现他要你们促成什么？你最终怎么选择？",
            "骷髅湾发现",
            "任务涉及买卖被奴役者，她与萨姆转而救人。"
        ],
        [
            "办完那件事之后，他把你派到哪里？谁在那里教了你？",
            "在红沙漠接受",
            "阿罗宾把她派去红沙漠，由无声大师教导。"
        ],
        [
            "红沙漠的安塞尔背叛后，是你亲手杀了她吗？",
            "安塞尔叛变",
            "瑟莱娜返回据点并救人，最终放安塞尔离开。"
        ]
    ]
}


def evaluate(client, results):
    for role, turns in CASES.items():
        user_id = uuid4().hex
        results[role] = []
        for index, (question, expected_source, expected_facts) in enumerate(turns, start=1):
            _, messages, html, _ = client.predict(question, role, user_id, api_name="/_send_message")
            assert len(messages) == index * 2, f"Conversation history did not continue for {role}"
            assert messages[-2]["content"] == question and messages[-1]["role"] == "assistant"
            sources = [unescape(match) for match in re.findall(r'<div class="source-item"><strong>(.*?)</strong>', html)]
            rank = next((rank for rank, title in enumerate(sources, start=1) if expected_source in title), None)
            results[role].append({
                "turn": index,
                "question": question,
                "expected_source": expected_source,
                "expected_facts": expected_facts,
                "sources": sources,
                "target_rank": rank,
                "answer": messages[-1]["content"],
            })
            print(f"{role} turn {index}: {len(sources)} sources, target rank={rank}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:7860/")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = {}
    client = Client(args.url, verbose=False)
    try:
        evaluate(client, results)
    finally:
        client.close()
        report = {"utc_time": datetime.now(timezone.utc).isoformat(), "dialogues": results}
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
