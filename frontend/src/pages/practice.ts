import type { Question, Attempt, AIReview } from '../types';
import { call } from '../api/client';
import { navigate } from '../router';
import { renderEmpty, renderError, renderLoading, el, toast } from '../ui/common';
import { renderTextarea } from '../ui/forms';
import { renderMarkdown } from '../utils/markdown';

export function renderPractice(params: Record<string, string>): HTMLElement {
  const questionId = params.question_id;
  const wrap = el('div');
  const state = {
    question: null as Question | null,
    attempt: null as (Attempt & { review?: AIReview }) | null,
    loading: true,
    error: null as string | null,
  };

  async function load() {
    if (!questionId) {
      state.loading = true;
      update();
      try {
        const dashboard = await call((a) => a.dashboard());
        const first = dashboard?.today_trainings[0];
        if (first) {
          navigate('practice', { question_id: first.id });
          return;
        }
        state.error = '暂无训练题目';
      } catch (e) {
        state.error = e instanceof Error ? e.message : '加载失败';
      } finally {
        state.loading = false;
      }
      update();
      return;
    }
    state.loading = true;
    state.error = null;
    update();
    try {
      state.question = await call((a) => a.getQuestion(questionId));
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  async function submitAnswer(answer: string) {
    const attempt = await call((a) => a.createAttempt(questionId, { answer_text: answer }));
    state.attempt = attempt ? { ...attempt, review: undefined } : null;
    toast('答案已提交');
    update();
  }

  async function review() {
    if (!state.attempt) return;
    try {
      const review = await call((a) => a.reviewAttempt(state.attempt!.id));
      state.attempt.review = review ?? undefined;
      toast('讲评完成');
    } catch (e) {
      toast(e instanceof Error ? e.message : '讲评失败');
    }
    update();
  }

  async function markEvidence() {
    if (!state.attempt?.review) return;
    const record = await call((a) => a.listRecords());
    const target = record?.find((r) => r.attempt_id === state.attempt!.id);
    if (!target) {
      toast('训练记录未生成');
      return;
    }
    await call((a) => a.createEvidence({
      training_record_id: target.id,
      title: '能力证据',
      content: state.question?.stem ?? '',
      can_be_resume_line: true,
    }));
    toast('已标记为证据');
  }

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [el('h1', {}, ['练习页']), el('p', {}, ['作答、评分、讲评、复盘在一页内完成。'])]),
      ])
    );

    if (state.loading) {
      wrap.append(renderLoading());
      return;
    }
    if (state.error) {
      wrap.append(renderError(state.error, load));
      return;
    }
    if (!state.question) {
      wrap.append(renderEmpty('未选择题目', { label: '去课程库', onClick: () => navigate('courses') }));
      return;
    }

    const q = state.question;
    const locked = state.attempt?.submit_status === 'submitted' || state.attempt?.submit_status === 'reviewed';

    const left = el('div', { className: 'pane' }, [
      el('h3', {}, ['题目与知识点']),
      el('div', { className: 'stack', style: 'margin-top:12px;' }, [
        el('div', { className: 'box big-box markdown-body' }, [el('div', { innerHTML: renderMarkdown(q.stem) })]),
        el('div', { className: 'box' }, [`知识点：${q.knowledge_point_ids.join('、')}`]),
      ]),
    ]);

    const answerField = renderTextarea('', locked ? state.attempt!.answer_text : '', { placeholder: '在此输入 Markdown 作答...', rows: 10 });
    if (locked) answerField.textarea.disabled = true;

    const submitBtn = el('button', { className: 'btn primary' }, ['提交答案']) as HTMLButtonElement;
    const draftBtn = el('button', { className: 'btn' }, ['保存草稿']) as HTMLButtonElement;
    submitBtn.disabled = locked;
    draftBtn.disabled = locked;

    submitBtn.addEventListener('click', () => submitAnswer(answerField.textarea.value));
    draftBtn.addEventListener('click', () => toast('草稿已保存（本地）'));

    const middle = el('div', { className: 'pane' }, [
      el('h3', {}, ['作答区']),
      el('div', { className: 'stack', style: 'margin-top:12px;' }, [
        answerField.row,
        el('div', { className: 'btn-row' }, [draftBtn, submitBtn]),
      ]),
    ]);

    const right = el('div', { className: 'pane' });
    right.append(el('h3', {}, ['AI 讲评']));
    const reviewStack = el('div', { className: 'stack', style: 'margin-top:12px;' });

    if (!state.attempt) {
      reviewStack.append(el('div', { className: 'empty' }, ['提交答案后触发讲评']));
    } else if (!state.attempt.review) {
      const reviewBtn = el('button', { className: 'btn primary' }, ['请求 AI 讲评']);
      reviewBtn.addEventListener('click', review);
      reviewStack.append(reviewBtn);
    } else {
      const r = state.attempt.review;
      reviewStack.append(
        el('div', { className: 'box' }, [`评分：${r.score}`]),
        el('div', { className: 'box' }, [`错因：${r.mistake_reason}`]),
        el('div', { className: 'box' }, [`建议：${r.suggestion}`]),
        r.next_review_at ? el('div', { className: 'box' }, [`下次复习：${r.next_review_at.slice(0, 10)}`]) : el('span'),
        el('div', { className: 'btn-row' }, [
          el('button', { className: 'btn primary' }, ['标记为证据']),
          el('button', { className: 'btn' }, ['重新作答']),
        ])
      );
      const markBtn = reviewStack.querySelectorAll('button')[0];
      const retryBtn = reviewStack.querySelectorAll('button')[1];
      markBtn.addEventListener('click', markEvidence);
      retryBtn.addEventListener('click', () => {
        state.attempt = null;
        update();
      });
    }
    right.append(reviewStack);

    const screen = el('div', { className: 'screen screen-4' }, [left, middle, right]);
    wrap.append(screen);
  }

  load();
  return wrap;
}
