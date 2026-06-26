import type { Dashboard } from '../types';
import { call } from '../api/client';
import { navigate } from '../router';
import { renderCard, renderEmpty, renderError, renderLoading, renderTable, el } from '../ui/common';

export function renderHome(): HTMLElement {
  const wrap = el('div');
  const state = { data: null as Dashboard | null, loading: true, error: null as string | null };

  async function load() {
    state.loading = true;
    state.error = null;
    update();
    try {
      state.data = await call((a) => a.dashboard());
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [
          el('h1', {}, ['首页']),
          el('p', {}, ['今天练什么，今天复习什么，哪里最薄弱。']),
        ]),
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
    if (!state.data) {
      wrap.append(renderEmpty());
      return;
    }

    const d = state.data;

    const trainBody = el('div', { className: 'card-body' });
    if (d.today_trainings.length === 0) {
      trainBody.append(renderEmpty('今日暂无训练任务', { label: '去课程库', onClick: () => navigate('courses') }));
    } else {
      d.today_trainings.forEach((t) => {
        const sec = el('div', { className: 'section' }, [
          el('strong', {}, [t.title]),
          el('div', { className: 'muted' }, [t.subtitle]),
        ]);
        trainBody.append(sec);
      });
      const actions = el('div', { className: 'btn-row' });
      const primary = el('button', { className: 'btn primary' }, ['开始今日训练']);
      primary.addEventListener('click', () => {
        const first = d.today_trainings[0];
        if (first) navigate('practice', { question_id: first.id });
      });
      actions.append(primary);
      trainBody.append(actions);
    }

    const reviewBody = el('div', { className: 'card-body' });
    if (d.today_reviews.length === 0) {
      reviewBody.append(renderEmpty('今日暂无复习任务'));
    } else {
      const headers = ['题目', '原因', '上次分数'];
      const rows = d.today_reviews.map((r) => [r.title, r.reason, String(r.last_score ?? '-')]);
      const table = renderTable(headers, rows, (idx) => {
        const task = d.today_reviews[idx];
        if (task) navigate('review', { task_id: task.task_id });
      });
      reviewBody.append(table);
    }

    const weakBody = el('div', { className: 'card-body' });
    if (d.weak_points.length === 0) {
      weakBody.append(renderEmpty('暂无薄弱知识点'));
    } else {
      d.weak_points.forEach((wp) => {
        const mini = el('div', { className: 'mini' }, [
          el('strong', {}, [wp.title]),
          el('span', { className: 'muted' }, [`掌握度 ${wp.mastery_level}%`]),
        ]);
        weakBody.append(mini);
      });
    }

    const recentBody = el('div', { className: 'card-body' });
    if (d.recent_reviews.length === 0) {
      recentBody.append(renderEmpty('最近无 AI 讲评'));
    } else {
      d.recent_reviews.forEach((r) => {
        recentBody.append(
          el('div', { className: 'box big-box' }, [
            el('strong', {}, [`题目：${r.title}`]),
            el('div', { className: 'muted' }, [`评分 ${r.score}，${r.suggestion}`]),
          ])
        );
      });
    }

    const grid = el('div', { className: 'grid-2' }, [
      el('div', { className: 'stack' }, [
        renderCard('今日训练', trainBody, el('span', { className: 'tag primary' }, ['主入口'])),
        renderCard('今日复习', reviewBody, el('span', { className: 'tag good' }, ['优先处理'])),
      ]),
      el('div', { className: 'stack' }, [
        renderCard('薄弱知识点', weakBody, el('span', { className: 'tag warn' }, ['需要强化'])),
        renderCard('最近 AI 讲评', recentBody),
      ]),
    ]);

    const trendBody = el('div', { className: 'card-body' }, [
      el('div', { className: 'box big-box' }, ['本周训练曲线 / 复习曲线 / 薄弱点下降趋势']),
    ]);
    const trendCard = renderCard('本周趋势', trendBody, el('span', { className: 'tag' }, [`完成率 ${Math.round((d.today_completion.reviewed + d.today_completion.trained) / Math.max(1, d.today_completion.total) * 100)}%`]));

    wrap.append(grid, trendCard);

    if (d.course_progress.length === 0) {
      const emptyCourse = renderCard('课程进度', renderEmpty('没有课程', { label: '创建课程', onClick: () => navigate('courses') }));
      grid.append(emptyCourse);
    }
  }

  load();
  return wrap;
}
