import type {
  Adapter,
  ApiResponse,
  Course,
  Module,
  KnowledgePoint,
  Question,
  Attempt,
  AIReview,
  ReviewTask,
  TrainingRecord,
  EvidenceItem,
  Dashboard,
} from '../types';

function ok<T>(data: T): ApiResponse<T> {
  return { success: true, data, error: null };
}

function fail<T>(code: string, message: string, detail?: string): ApiResponse<T> {
  return { success: false, data: null, error: { code, message, detail } };
}

let idSeq = 1;
function uid(prefix: string) {
  return `${prefix}_${Date.now().toString(36)}_${idSeq++}`;
}

function now() {
  return new Date().toISOString();
}

export const mockOptions = {
  reviewShouldFail: false,
  generateShouldFail: false,
};

const courses: Course[] = [
  { id: 'course_1', name: '计算机基础', source_type: 'manual', status: 'active', created_at: now(), updated_at: now() },
  { id: 'course_2', name: '网络协议', source_type: 'url', status: 'active', created_at: now(), updated_at: now() },
  { id: 'course_3', name: '支付业务', source_type: 'markdown', status: 'active', created_at: now(), updated_at: now() },
];

const modules: Module[] = [
  { id: 'mod_1', course_id: 'course_2', title: 'TCP 基础', order_no: 1, status: 'learning', created_at: now(), updated_at: now() },
  { id: 'mod_2', course_id: 'course_2', title: 'HTTP 与 HTTPS', order_no: 2, status: 'not_started', created_at: now(), updated_at: now() },
  { id: 'mod_3', course_id: 'course_3', title: '清结算流程', order_no: 1, status: 'learning', created_at: now(), updated_at: now() },
];

const knowledgePoints: KnowledgePoint[] = [
  { id: 'kp_1', module_id: 'mod_1', title: 'TCP 三次握手', mastery_level: 62, status: 'learning', created_at: now(), updated_at: now() },
  { id: 'kp_2', module_id: 'mod_1', title: 'TCP 拥塞控制', mastery_level: 42, status: 'weak', created_at: now(), updated_at: now() },
  { id: 'kp_3', module_id: 'mod_2', title: 'TLS 握手', mastery_level: 55, status: 'weak', created_at: now(), updated_at: now() },
];

const questions: Question[] = [
  {
    id: 'q_1',
    course_id: 'course_2',
    module_id: 'mod_1',
    knowledge_point_ids: ['kp_1'],
    status: 'published',
    question_type: 'short_answer',
    difficulty: 'medium',
    stem: '解释 TCP 三次握手为什么不是两次。',
    reference_answer: '两次握手无法防止历史重复连接初始化，三次握手通过 SYN-ACK 序号交换让双方都能确认对方接收能力正常。',
    scoring_rubric: '提到历史连接 30%；提到双方确认 40%；提到序号交换 30%。',
    created_at: now(),
    updated_at: now(),
  },
];

const attempts: Attempt[] = [];
const reviews: AIReview[] = [];
const reviewTasks: ReviewTask[] = [];
const records: TrainingRecord[] = [];
const evidenceItems: EvidenceItem[] = [];

export const mockAdapter: Adapter = {
  health: async () => ok({ ok: true }),

  dashboard: async () => {
    const recentReviews = reviews
      .filter((r) => r.status === 'success')
      .slice(-3)
      .map((r) => {
        const a = attempts.find((x) => x.id === r.attempt_id);
        const q = a ? questions.find((x) => x.id === a.question_id) : undefined;
        return { id: r.id, title: q?.stem ?? '讲评', score: r.score, suggestion: r.suggestion };
      });

    const dashboard: Dashboard = {
      today_trainings: [
        { id: 'q_1', title: 'TCP 三次握手', subtitle: '网络协议 / TCP 基础' },
      ],
      today_reviews: reviewTasks
        .filter((t) => t.status === 'pending')
        .map((t) => {
          const a = attempts.find((x) => x.id === t.attempt_id);
          const q = questions.find((x) => x.id === t.question_id);
          return { id: q?.id ?? t.question_id, task_id: t.id, title: q?.stem ?? '复习题', reason: t.reason, last_score: a?.score };
        }),
      weak_points: knowledgePoints
        .filter((kp) => kp.mastery_level < 60)
        .map((kp) => ({ id: kp.id, title: kp.title, mastery_level: kp.mastery_level })),
      recent_reviews: recentReviews,
      weekly_stats: [
        { day: '周一', trained: 1, reviewed: 0 },
        { day: '周二', trained: 2, reviewed: 1 },
        { day: '周三', trained: 0, reviewed: 0 },
        { day: '周四', trained: 1, reviewed: 1 },
        { day: '周五', trained: 2, reviewed: 0 },
        { day: '周六', trained: 1, reviewed: 2 },
        { day: '周日', trained: 0, reviewed: 0 },
      ],
      today_completion: { trained: 1, reviewed: 0, total: 2 },
      course_progress: courses
        .filter((c) => c.status !== 'archived')
        .map((c) => ({ id: c.id, name: c.name, progress: c.id === 'course_2' ? 36 : c.id === 'course_1' ? 28 : 4 })),
    };
    return ok(dashboard);
  },

  listCourses: async () => ok([...courses]),

  createCourse: async (body) => {
    if (!body.name) return fail('VALIDATION_FAILED', '课程名不能为空');
    const course: Course = {
      id: uid('course'),
      name: body.name,
      source_type: body.source_type ?? 'manual',
      source_url: body.source_url,
      source_path: body.source_path,
      status: 'active',
      note: body.note,
      created_at: now(),
      updated_at: now(),
    };
    courses.push(course);
    return ok(course);
  },

  updateCourse: async (id, body) => {
    const course = courses.find((c) => c.id === id);
    if (!course) return fail('NOT_FOUND', '课程不存在');
    Object.assign(course, { ...body, updated_at: now() });
    return ok(course);
  },

  importCourse: async (id, body) => {
    const course = courses.find((c) => c.id === id);
    if (!course) return fail('NOT_FOUND', '课程不存在');
    course.source_type = 'markdown';
    course.source_path = body.source_path;
    course.updated_at = now();
    return ok({ job_id: uid('job'), source_path: body.source_path });
  },

  getCourse: async (id) => {
    const course = courses.find((c) => c.id === id);
    if (!course) return fail('NOT_FOUND', '课程不存在');
    const mods = modules.filter((m) => m.course_id === id);
    const kps = knowledgePoints.filter((kp) => mods.some((m) => m.id === kp.module_id));
    return ok({ ...course, modules: mods, knowledge_points: kps });
  },

  archiveCourse: async (id) => {
    const course = courses.find((c) => c.id === id);
    if (!course) return fail('NOT_FOUND', '课程不存在');
    course.status = 'archived';
    course.updated_at = now();
    return ok(course);
  },

  createModule: async (courseId, body) => {
    if (!body.title) return fail('VALIDATION_FAILED', '章节标题不能为空');
    const module: Module = {
      id: uid('mod'),
      course_id: courseId,
      title: body.title,
      order_no: body.order_no ?? modules.filter((m) => m.course_id === courseId).length + 1,
      status: body.status ?? 'not_started',
      note: body.note,
      created_at: now(),
      updated_at: now(),
    };
    modules.push(module);
    return ok(module);
  },

  updateModule: async (id, body) => {
    const module = modules.find((m) => m.id === id);
    if (!module) return fail('NOT_FOUND', '章节不存在');
    Object.assign(module, { ...body, updated_at: now() });
    return ok(module);
  },

  createKnowledgePoint: async (moduleId, body) => {
    if (!body.title) return fail('VALIDATION_FAILED', '知识点标题不能为空');
    const kp: KnowledgePoint = {
      id: uid('kp'),
      module_id: moduleId,
      title: body.title,
      mastery_level: body.mastery_level ?? 0,
      status: body.status ?? 'not_started',
      note: body.note,
      created_at: now(),
      updated_at: now(),
    };
    knowledgePoints.push(kp);
    return ok(kp);
  },

  updateKnowledgePoint: async (id, body) => {
    const kp = knowledgePoints.find((k) => k.id === id);
    if (!kp) return fail('NOT_FOUND', '知识点不存在');
    Object.assign(kp, { ...body, updated_at: now() });
    return ok(kp);
  },

  generateQuestions: async (courseId, req) => {
    if (mockOptions.generateShouldFail) {
      return fail('AI_CALL_FAILED', '题目生成失败', '模拟生成失败，已保留已有草稿');
    }
    const count = req.count ?? 2;
    const created: Question[] = [];
    for (let i = 0; i < count; i++) {
      const q: Question = {
        id: uid('q'),
        course_id: courseId,
        module_id: req.module_id,
        knowledge_point_ids: req.knowledge_point_ids ?? [],
        status: 'draft',
        question_type: req.question_type?.[0] ?? 'short_answer',
        difficulty: req.difficulty ?? 'medium',
        stem: `生成的题目 ${i + 1}：请说明 ${req.module_id} 相关知识点。`,
        reference_answer: '参考答案占位。',
        scoring_rubric: '评分要点占位。',
        created_at: now(),
        updated_at: now(),
      };
      questions.push(q);
      created.push(q);
    }
    return ok(created);
  },

  getQuestion: async (id) => {
    const q = questions.find((x) => x.id === id);
    if (!q) return fail('NOT_FOUND', '题目不存在');
    return ok(q);
  },

  updateQuestion: async (id, body) => {
    const q = questions.find((x) => x.id === id);
    if (!q) return fail('NOT_FOUND', '题目不存在');
    if (q.status === 'published') return fail('CONFLICT_DRAFT_STATE', '已发布题目不能直接修改');
    Object.assign(q, { ...body, updated_at: now() });
    return ok(q);
  },

  publishQuestion: async (id) => {
    const q = questions.find((x) => x.id === id);
    if (!q) return fail('NOT_FOUND', '题目不存在');
    q.status = 'published';
    q.updated_at = now();
    return ok(q);
  },

  createAttempt: async (questionId, body) => {
    const q = questions.find((x) => x.id === questionId);
    if (!q) return fail('NOT_FOUND', '题目不存在');
    const previous = attempts.filter((a) => a.question_id === questionId);
    const attempt: Attempt = {
      id: uid('att'),
      question_id: questionId,
      answer_text: body.answer_text,
      submit_status: 'submitted',
      submit_at: now(),
      version_no: previous.length + 1,
      created_at: now(),
    };
    attempts.push(attempt);
    return ok(attempt);
  },

  reviewAttempt: async (attemptId) => {
    const attempt = attempts.find((a) => a.id === attemptId);
    if (!attempt) return fail('NOT_FOUND', '作答不存在');
    if (mockOptions.reviewShouldFail) {
      return fail('AI_CALL_FAILED', 'AI 讲评失败', '可重试，作答已保存');
    }
    const review: AIReview = {
      id: uid('rev'),
      attempt_id: attemptId,
      provider: 'claude-codex',
      score: 82,
      mistake_reason: '关键点覆盖不全',
      suggestion: '补充异常场景和边界条件。',
      next_review_at: new Date(Date.now() + 86400000 * 2).toISOString(),
      status: 'success',
      raw_output: JSON.stringify({ score: 82, reason: '关键点覆盖不全', suggestion: '补充异常场景' }),
      created_at: now(),
    };
    reviews.push(review);
    attempt.score = review.score;
    attempt.submit_status = 'reviewed';

    const q = questions.find((x) => x.id === attempt.question_id);
    if (q) {
      const record: TrainingRecord = {
        id: uid('tr'),
        course_id: q.course_id,
        module_id: q.module_id,
        knowledge_point_ids: q.knowledge_point_ids,
        question_id: q.id,
        attempt_id: attempt.id,
        ai_review_id: review.id,
        summary: `${q.stem} 得分 ${review.score}`,
        evidence_flag: false,
        created_at: now(),
      };
      records.push(record);

      if (review.score < 85) {
        const task: ReviewTask = {
          id: uid('rt'),
          question_id: q.id,
          attempt_id: attempt.id,
          due_date: new Date().toISOString().slice(0, 10),
          priority: review.score < 70 ? 'high' : 'medium',
          reason: review.score < 70 ? '连续低分' : '到期复习',
          status: 'pending',
          generated_at: now(),
        };
        reviewTasks.push(task);
      }
    }
    return ok(review);
  },

  getAttempt: async (id) => {
    const a = attempts.find((x) => x.id === id);
    if (!a) return fail('NOT_FOUND', '作答不存在');
    const review = reviews.find((r) => r.attempt_id === id);
    return ok({ ...a, review });
  },

  listReviewToday: async () => {
    const today = new Date().toISOString().slice(0, 10);
    return ok(reviewTasks.filter((t) => t.status === 'pending' && t.due_date <= today));
  },

  completeReview: async (taskId, body) => {
    const task = reviewTasks.find((t) => t.id === taskId);
    if (!task) return fail('NOT_FOUND', '复习任务不存在');
    task.status = 'done';
    task.completed_at = now();
    const kpIds = questions.find((q) => q.id === task.question_id)?.knowledge_point_ids ?? [];
    knowledgePoints
      .filter((kp) => kpIds.includes(kp.id))
      .forEach((kp) => {
        kp.mastery_level = Math.min(100, (body.score ?? 80) + 5);
        kp.updated_at = now();
      });
    return ok(task);
  },

  skipReview: async (taskId, body) => {
    const task = reviewTasks.find((t) => t.id === taskId);
    if (!task) return fail('NOT_FOUND', '复习任务不存在');
    task.status = 'skipped';
    task.completed_at = now();
    task.skip_reason = body.reason;
    return ok(task);
  },

  listRecords: async () => {
    return ok([...records]);
  },

  createEvidence: async (body) => {
    const record = records.find((r) => r.id === body.training_record_id);
    if (!record) return fail('NOT_FOUND', '训练记录不存在');
    const evidence: EvidenceItem = {
      id: uid('evi'),
      training_record_id: body.training_record_id,
      title: body.title,
      content: body.content,
      can_be_resume_line: body.can_be_resume_line ?? false,
      created_at: now(),
    };
    evidenceItems.push(evidence);
    record.evidence_flag = true;
    return ok(evidence);
  },
};

// expose for tests
export const __mockData = { courses, modules, knowledgePoints, questions, attempts, reviews, reviewTasks, records, evidenceItems };
export function __resetMock() {
  [courses, modules, knowledgePoints, questions, attempts, reviews, reviewTasks, records, evidenceItems].forEach((arr) => (arr.length = 0));
  mockOptions.reviewShouldFail = false;
  mockOptions.generateShouldFail = false;
  courses.push(
    { id: 'course_1', name: '计算机基础', source_type: 'manual', status: 'active', created_at: now(), updated_at: now() },
    { id: 'course_2', name: '网络协议', source_type: 'url', status: 'active', created_at: now(), updated_at: now() },
    { id: 'course_3', name: '支付业务', source_type: 'markdown', status: 'active', created_at: now(), updated_at: now() }
  );
  modules.push(
    { id: 'mod_1', course_id: 'course_2', title: 'TCP 基础', order_no: 1, status: 'learning', created_at: now(), updated_at: now() },
    { id: 'mod_2', course_id: 'course_2', title: 'HTTP 与 HTTPS', order_no: 2, status: 'not_started', created_at: now(), updated_at: now() },
    { id: 'mod_3', course_id: 'course_3', title: '清结算流程', order_no: 1, status: 'learning', created_at: now(), updated_at: now() }
  );
  knowledgePoints.push(
    { id: 'kp_1', module_id: 'mod_1', title: 'TCP 三次握手', mastery_level: 62, status: 'learning', created_at: now(), updated_at: now() },
    { id: 'kp_2', module_id: 'mod_1', title: 'TCP 拥塞控制', mastery_level: 42, status: 'weak', created_at: now(), updated_at: now() },
    { id: 'kp_3', module_id: 'mod_2', title: 'TLS 握手', mastery_level: 55, status: 'weak', created_at: now(), updated_at: now() }
  );
  questions.push({
    id: 'q_1',
    course_id: 'course_2',
    module_id: 'mod_1',
    knowledge_point_ids: ['kp_1'],
    status: 'published',
    question_type: 'short_answer',
    difficulty: 'medium',
    stem: '解释 TCP 三次握手为什么不是两次。',
    reference_answer: '两次握手无法防止历史重复连接初始化，三次握手通过 SYN-ACK 序号交换让双方都能确认对方接收能力正常。',
    scoring_rubric: '提到历史连接 30%；提到双方确认 40%；提到序号交换 30%。',
    created_at: now(),
    updated_at: now(),
  });
}
