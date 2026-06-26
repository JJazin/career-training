import { describe, it, expect, beforeEach } from 'vitest';
import { mockAdapter, __resetMock, mockOptions } from '../src/api/mockAdapter';

describe('mock adapter', () => {
  beforeEach(() => {
    __resetMock();
  });

  it('returns dashboard with today trainings', async () => {
    const res = await mockAdapter.dashboard();
    expect(res.success).toBe(true);
    expect(res.data?.today_trainings.length).toBeGreaterThan(0);
  });

  it('creates a course and lists it', async () => {
    await mockAdapter.createCourse({ name: '测试课程', source_type: 'manual' });
    const list = await mockAdapter.listCourses();
    expect(list.data?.some((c) => c.name === '测试课程')).toBe(true);
  });

  it('validates course name', async () => {
    const res = await mockAdapter.createCourse({});
    expect(res.success).toBe(false);
    expect(res.error?.code).toBe('VALIDATION_FAILED');
  });

  it('creates module and knowledge point', async () => {
    const course = (await mockAdapter.createCourse({ name: '新课程' })).data!;
    const mod = await mockAdapter.createModule(course.id, { title: '第一章' });
    expect(mod.success).toBe(true);
    const kp = await mockAdapter.createKnowledgePoint(mod.data!.id, { title: '知识点 A' });
    expect(kp.success).toBe(true);
  });

  it('generates question drafts', async () => {
    const res = await mockAdapter.generateQuestions('course_2', { module_id: 'mod_1', count: 2 });
    expect(res.success).toBe(true);
    expect(res.data?.length).toBe(2);
    expect(res.data?.[0].status).toBe('draft');
  });

  it('publishes a draft question', async () => {
    const drafts = (await mockAdapter.generateQuestions('course_2', { module_id: 'mod_1', count: 1 })).data!;
    const published = await mockAdapter.publishQuestion(drafts[0].id);
    expect(published.data?.status).toBe('published');
  });

  it('submits an attempt and reviews it', async () => {
    const attempt = (await mockAdapter.createAttempt('q_1', { answer_text: '我的答案' })).data!;
    expect(attempt.submit_status).toBe('submitted');
    const review = (await mockAdapter.reviewAttempt(attempt.id)).data!;
    expect(review.score).toBeGreaterThan(0);
    const fetched = (await mockAdapter.getAttempt(attempt.id)).data!;
    expect(fetched.review).toBeDefined();
  });

  it('keeps attempt when review fails', async () => {
    mockOptions.reviewShouldFail = true;
    const attempt = (await mockAdapter.createAttempt('q_1', { answer_text: '我的答案' })).data!;
    const review = await mockAdapter.reviewAttempt(attempt.id);
    expect(review.success).toBe(false);
    const fetched = (await mockAdapter.getAttempt(attempt.id)).data!;
    expect(fetched.answer_text).toBe('我的答案');
  });

  it('generates review tasks for low score', async () => {
    const attempt = (await mockAdapter.createAttempt('q_1', { answer_text: '我的答案' })).data!;
    await mockAdapter.reviewAttempt(attempt.id);
    const tasks = (await mockAdapter.listReviewToday()).data!;
    expect(tasks.length).toBeGreaterThan(0);
    expect(tasks[0].reason).toBeTruthy();
  });

  it('completes a review task', async () => {
    const attempt = (await mockAdapter.createAttempt('q_1', { answer_text: '我的答案' })).data!;
    await mockAdapter.reviewAttempt(attempt.id);
    const task = (await mockAdapter.listReviewToday()).data![0];
    const completed = (await mockAdapter.completeReview(task.id, { score: 90 })).data!;
    expect(completed.status).toBe('done');
  });

  it('marks evidence', async () => {
    const attempt = (await mockAdapter.createAttempt('q_1', { answer_text: '我的答案' })).data!;
    await mockAdapter.reviewAttempt(attempt.id);
    const record = (await mockAdapter.listRecords()).data![0];
    const evidence = (await mockAdapter.createEvidence({
      training_record_id: record.id,
      title: '证据',
      content: '内容',
    })).data!;
    expect(evidence.training_record_id).toBe(record.id);
  });
});
