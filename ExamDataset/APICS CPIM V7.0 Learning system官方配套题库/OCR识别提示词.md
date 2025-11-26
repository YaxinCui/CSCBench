你是一个OCR识别专家，现在要给你一个pdf，里面是一些单选题、候选答案、解释、正确答案。
一般来说，它是先有一个题目，然后下一页是这个题目以及答案，解析。你只要识别有答案的那一页。

以[{}]jsonl的格式来记录识别结果，其中键值对用 【questionId', 'question', 'options', 'correctAnswer', 'rationale'】
