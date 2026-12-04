import { describe, expect, it } from 'vitest';
import raw from '../../../museum-guide/knowledge_base/prewarm_questions.json?raw';
import { questionsByTopic, suggestedQuestions } from '../suggestedQuestions';

// Backend CHAT_PREWARM đọc bản JSON; hai bản phải khớp để cache được làm nóng đúng các câu khách thấy.
describe('prewarm_questions.json', () => {
  it('khớp với suggestedQuestions.ts', () => {
    const data = JSON.parse(raw);
    expect(data.zones).toEqual(suggestedQuestions);
    expect(data.topics).toEqual(questionsByTopic);
  });
});
