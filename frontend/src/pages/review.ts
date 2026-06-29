import type { ReviewTask, Question, Attempt, AIReview } from '../types';
import { call } from '../api/client';
import { renderCard, renderEmpty, renderError, renderLoading, renderTable, el, toast } from '../ui/common';
import { renderInput, renderTextarea } from '../ui/forms';

export function renderReview(params: Record<string, string>): HTMLElement {
  const wrap = el('div');
  const state = {
    tasks: [] as ReviewTask[],
    questions: {} as Record<string, Question>,
    attempts: {} as Record<string, Attempt & { review?: AIReview }>,
    loading: true,
    error: null as string | null,
  };

  async function load() {
    state.loading = true;
    state.error = null;
    update();
    try {
      state.tasks = await call((a) => a.listReviewToday()) ?? [];
      for (const t of state.tasks) {
        if (!state.questions[t.question_id]) {
          state.questions[t.question_id] = (await call((a) => a.getQuestion(t.question_id)))!;
        }
        if (!state.attempts[t.attempt_id]) {
          state.attempts[t.attempt_id] = (await call((a) => a.getAttempt(t.attempt_id)))!;
        }
      }
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  async function complete(task: ReviewTask, score: number, note: string) {
    await call((a) => a.completeReview(task.id, { score, note }));
    toast('复习完成');
    load();
  }

  async function skip(task: ReviewTask, reason: string) {
    await call((a) => a.skipReview(task.id, { reason }));
    toast('已跳过');
    load();
  }

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [el('h1', {}, ['复习页']), el('p', {}, ['明确今天复习什么，以及为什么复习。'])]),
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

    const listBody = el('div', { className: 'card-body' });
    if (state.tasks.length === 0) {
      listBody.append(renderEmpty('今天没有复习任务'));
    } else {
      const headers = ['题目', '原因', '优先级'];
      const rows = state.tasks.map((t) => [
        state.questions[t.question_id]?.stem ?? t.question_id,
        t.reason,
        t.priority === 'high' ? '高' : t.priority === 'medium' ? '中' : '低',
      ]);
      const table = renderTable(headers, rows);
      listBody.append(table);
    }

    const detailBody = el('div', { className: 'card-body' });
    const selectedId = params.task_id;
    const selected = selectedId ? state.tasks.find((t) => t.id === selectedId) : state.tasks[0];

    if (!selected) {
      detailBody.append(renderEmpty('选择一条复习任务'));
    } else {
      const attempt = state.attempts[selected.attempt_id];
      const scoreField = renderInput('本次得分', String(attempt?.score ?? 80), { type: 'number' });
      const noteField = renderTextarea('复习笔记', '', { rows: 3 });
      const skipReasonField = renderTextarea('跳过原因', '', { placeholder: '例如：今天已线下复习', rows: 2 });
      detailBody.append(
        el('div', { className: 'section' }, [el('strong', {}, ['上次得分']), el('div', { className: 'muted' }, [String(attempt?.score ?? '-')])]),
        el('div', { className: 'section' }, [el('strong', {}, ['复习原因']), el('div', { className: 'muted' }, [selected.reason])]),
        el('div', { className: 'section' }, [el('strong', {}, ['复习内容']), scoreField.row, noteField.row, skipReasonField.row]),
        el('div', { className: 'btn-row' }, [
          el('button', { className: 'btn' }, ['跳过']),
          el('button', { className: 'btn primary' }, ['完成复习']),
        ])
      );
      const skipBtn = detailBody.querySelectorAll('button')[0];
      const completeBtn = detailBody.querySelectorAll('button')[1];
      skipBtn.addEventListener('click', () => {
        const reason = skipReasonField.textarea.value.trim();
        if (reason) skip(selected, reason);
      });
      completeBtn.addEventListener('click', () => {
        complete(selected, Number(scoreField.input.value), noteField.textarea.value);
      });
    }

    const grid = el('div', { className: 'grid-2' }, [
      renderCard('今日待复习', listBody, el('span', { className: 'tag warn' }, [`${state.tasks.length} 条`])),
      renderCard('复习详情', detailBody),
    ]);
    wrap.append(grid);
  }

  load();
  return wrap;
}
