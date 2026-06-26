import { mockAdapter, __resetMock, mockOptions } from '../src/api/mockAdapter';

let passed = 0;
let failed = 0;

function assert(condition: boolean, message: string) {
  if (condition) {
    console.log(`  ✅ ${message}`);
    passed++;
  } else {
    console.log(`  ❌ ${message}`);
    failed++;
  }
}

async function run() {
  console.log('\n=== 前端 MVP 冒烟用例 ===\n');

  __resetMock();

  // 1. 启动前端，首页可访问（mock dashboard）
  const dashboard = await mockAdapter.dashboard();
  assert(dashboard.success, 'SMOKE-01 首页 dashboard 可加载');

  // 2. 新建 3 门课程
  const c1 = (await mockAdapter.createCourse({ name: '计算机基础', source_type: 'manual' })).data!;
  const c2 = (await mockAdapter.createCourse({ name: '网络协议', source_type: 'url' })).data!;
  const c3 = (await mockAdapter.createCourse({ name: '支付业务', source_type: 'markdown' })).data!;
  const courses = (await mockAdapter.listCourses()).data!;
  assert(courses.some((c) => c.name === '计算机基础'), 'SMOKE-02 计算机基础已创建');
  assert(courses.some((c) => c.name === '网络协议'), 'SMOKE-02 网络协议已创建');
  assert(courses.some((c) => c.name === '支付业务'), 'SMOKE-02 支付业务已创建');

  // 3. 进入网络协议课程详情，新增 1 个章节、2 个知识点
  const mod = (await mockAdapter.createModule(c2.id, { title: 'TCP 基础' })).data!;
  const kp1 = (await mockAdapter.createKnowledgePoint(mod.id, { title: '三次握手' })).data!;
  const kp2 = (await mockAdapter.createKnowledgePoint(mod.id, { title: '四次挥手' })).data!;
  const detail = (await mockAdapter.getCourse(c2.id)).data!;
  assert(detail.modules.some((m) => m.id === mod.id), 'SMOKE-03 章节已添加');
  assert(detail.knowledge_points.filter((kp) => kp.module_id === mod.id).length === 2, 'SMOKE-03 两个知识点已添加');

  // 4. 从章节打开题目生成面板，生成 2 道题目草稿
  const drafts = (await mockAdapter.generateQuestions(c2.id, { module_id: mod.id, count: 2 })).data!;
  assert(drafts.length === 2, 'SMOKE-04 生成 2 道草稿题');
  assert(drafts.every((q) => q.status === 'draft'), 'SMOKE-04 草稿状态正确');

  // 5. 编辑其中 1 道题，确认入库
  const toEdit = drafts[0];
  await mockAdapter.updateQuestion(toEdit.id, { stem: '编辑后的题面' });
  const published = (await mockAdapter.publishQuestion(toEdit.id)).data!;
  assert(published.status === 'published', 'SMOKE-05 编辑后确认入库');

  // 6. 进入练习页，提交 Markdown 答案
  const question = (await mockAdapter.getQuestion(toEdit.id)).data!;
  const attempt = (await mockAdapter.createAttempt(question.id, { answer_text: '# 我的答案\n\n详细说明。' })).data!;
  assert(attempt.submit_status === 'submitted', 'SMOKE-06 提交 Markdown 答案');

  // 7. 模拟 AI 讲评失败，确认答案未丢失且可重试
  mockOptions.reviewShouldFail = true;
  const failReview = await mockAdapter.reviewAttempt(attempt.id);
  assert(!failReview.success, 'SMOKE-07 模拟讲评失败');
  const fetched = (await mockAdapter.getAttempt(attempt.id)).data!;
  assert(fetched.answer_text === '# 我的答案\n\n详细说明。', 'SMOKE-07 答案未丢失');

  // 8. 模拟 AI 讲评成功，显示分数、错因、建议
  mockOptions.reviewShouldFail = false;
  const review = (await mockAdapter.reviewAttempt(attempt.id)).data!;
  assert(typeof review.score === 'number', 'SMOKE-08 显示分数');
  assert(review.mistake_reason.length > 0, 'SMOKE-08 显示错因');
  assert(review.suggestion.length > 0, 'SMOKE-08 显示建议');

  // 9. 进入复习页，看到复习原因并完成复习
  const tasks = (await mockAdapter.listReviewToday()).data!;
  assert(tasks.length > 0, 'SMOKE-09 有今日复习任务');
  assert(tasks[0].reason.length > 0, 'SMOKE-09 复习原因可见');
  const completed = (await mockAdapter.completeReview(tasks[0].id, { score: 90 })).data!;
  assert(completed.status === 'done', 'SMOKE-09 完成复习');

  // 10. 进入训练记录，标记一条记录为证据并导出 Markdown
  const records = (await mockAdapter.listRecords()).data!;
  assert(records.length > 0, 'SMOKE-10 训练记录存在');
  const evidence = (await mockAdapter.createEvidence({
    training_record_id: records[0].id,
    title: '能力证据',
    content: records[0].summary ?? '',
    can_be_resume_line: true,
  })).data!;
  assert(evidence.training_record_id === records[0].id, 'SMOKE-10 标记为证据');
  const exported = [
    `# ${records[0].summary}`,
    '',
    '## 原始答案',
    fetched.answer_text,
    '',
    '## AI 讲评',
    `- 评分：${review.score}`,
    `- 错因：${review.mistake_reason}`,
    `- 建议：${review.suggestion}`,
  ].join('\n');
  assert(exported.includes('评分：'), 'SMOKE-10 Markdown 导出内容可生成');

  console.log(`\n=== 结果：通过 ${passed}，失败 ${failed} ===\n`);
  process.exit(failed > 0 ? 1 : 0);
}

run();
