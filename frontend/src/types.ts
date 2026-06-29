export interface ApiResponse<T> {
  success: boolean;
  data: T | null;
  error: { code: string; message: string; detail?: string } | null;
}

export type SourceType = 'manual' | 'url' | 'markdown';
export type CourseStatus = 'draft' | 'active' | 'archived';
export type ModuleStatus = 'not_started' | 'learning' | 'mastered' | 'reviewing';
export type KnowledgePointStatus = 'not_started' | 'learning' | 'mastered' | 'weak';
export type QuestionStatus = 'draft' | 'published' | 'archived';
export type QuestionType = 'short_answer' | 'scenario' | 'interview';
export type Difficulty = 'easy' | 'medium' | 'hard';

export interface Course {
  id: string;
  name: string;
  source_type: SourceType;
  source_url?: string;
  source_path?: string;
  status: CourseStatus;
  note?: string;
  created_at: string;
  updated_at: string;
}

export interface Module {
  id: string;
  course_id: string;
  title: string;
  order_no: number;
  status: ModuleStatus;
  note?: string;
  created_at: string;
  updated_at: string;
}

export interface KnowledgePoint {
  id: string;
  module_id: string;
  title: string;
  mastery_level: number;
  status: KnowledgePointStatus;
  note?: string;
  created_at: string;
  updated_at: string;
}

export interface Question {
  id: string;
  course_id: string;
  module_id: string;
  knowledge_point_ids: string[];
  status: QuestionStatus;
  question_type: QuestionType;
  difficulty: Difficulty;
  stem: string;
  reference_answer: string;
  scoring_rubric: string;
  created_at: string;
  updated_at: string;
}

export interface Attempt {
  id: string;
  question_id: string;
  answer_text: string;
  score?: number;
  submit_status: 'draft' | 'submitted' | 'reviewed';
  submit_at?: string;
  version_no: number;
  created_at: string;
}

export interface AIReview {
  id: string;
  attempt_id: string;
  provider: string;
  score: number;
  mistake_reason: string;
  suggestion: string;
  next_review_at?: string;
  status: 'success' | 'failed' | 'manual_fixed';
  raw_output?: string;
  created_at: string;
}

export interface ReviewTask {
  id: string;
  question_id: string;
  attempt_id: string;
  due_date: string;
  priority: 'high' | 'medium' | 'low';
  reason: string;
  status: 'pending' | 'done' | 'skipped';
  generated_at: string;
  completed_at?: string;
  skip_reason?: string;
}

export interface TrainingRecord {
  id: string;
  course_id: string;
  module_id: string;
  knowledge_point_ids: string[];
  question_id: string;
  attempt_id: string;
  ai_review_id?: string;
  summary?: string;
  evidence_flag: boolean;
  created_at: string;
}

export interface EvidenceItem {
  id: string;
  training_record_id: string;
  title: string;
  content: string;
  can_be_resume_line: boolean;
  created_at: string;
}

export interface Dashboard {
  today_trainings: { id: string; title: string; subtitle: string }[];
  today_reviews: { id: string; task_id: string; title: string; reason: string; last_score?: number }[];
  weak_points: { id: string; title: string; mastery_level: number }[];
  recent_reviews: { id: string; title: string; score: number; suggestion: string }[];
  weekly_stats: { day: string; trained: number; reviewed: number }[];
  today_completion: { trained: number; reviewed: number; total: number };
  course_progress: { id: string; name: string; progress: number }[];
}

export interface GenerateRequest {
  module_id: string;
  knowledge_point_ids?: string[];
  question_type?: QuestionType[];
  difficulty?: Difficulty;
  count?: number;
}

export interface Adapter {
  health(): Promise<ApiResponse<{ ok: boolean }>>;
  dashboard(): Promise<ApiResponse<Dashboard>>;
  listCourses(): Promise<ApiResponse<Course[]>>;
  createCourse(body: Partial<Course>): Promise<ApiResponse<Course>>;
  updateCourse(id: string, body: Partial<Course>): Promise<ApiResponse<Course>>;
  importCourse(id: string, body: { source_path: string }): Promise<ApiResponse<{ job_id: string; source_path: string }>>;
  getCourse(id: string): Promise<ApiResponse<Course & { modules: Module[]; knowledge_points: KnowledgePoint[] }>>;
  archiveCourse(id: string): Promise<ApiResponse<Course>>;
  createModule(courseId: string, body: Partial<Module>): Promise<ApiResponse<Module>>;
  updateModule(id: string, body: Partial<Module>): Promise<ApiResponse<Module>>;
  createKnowledgePoint(moduleId: string, body: Partial<KnowledgePoint>): Promise<ApiResponse<KnowledgePoint>>;
  updateKnowledgePoint(id: string, body: Partial<KnowledgePoint>): Promise<ApiResponse<KnowledgePoint>>;
  generateQuestions(courseId: string, req: GenerateRequest): Promise<ApiResponse<Question[]>>;
  getQuestion(id: string): Promise<ApiResponse<Question>>;
  updateQuestion(id: string, body: Partial<Question>): Promise<ApiResponse<Question>>;
  publishQuestion(id: string): Promise<ApiResponse<Question>>;
  createAttempt(questionId: string, body: { answer_text: string }): Promise<ApiResponse<Attempt>>;
  reviewAttempt(attemptId: string): Promise<ApiResponse<AIReview>>;
  getAttempt(id: string): Promise<ApiResponse<Attempt & { review?: AIReview }>>;
  listReviewToday(): Promise<ApiResponse<ReviewTask[]>>;
  completeReview(taskId: string, body: { score?: number; note?: string }): Promise<ApiResponse<ReviewTask>>;
  skipReview(taskId: string, body: { reason: string }): Promise<ApiResponse<ReviewTask>>;
  listRecords(): Promise<ApiResponse<TrainingRecord[]>>;
  createEvidence(body: { training_record_id: string; title: string; content: string; can_be_resume_line?: boolean }): Promise<ApiResponse<EvidenceItem>>;
}
