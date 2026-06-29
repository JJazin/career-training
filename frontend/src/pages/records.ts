import type { TrainingRecord, Question, Attempt, AIReview } from '../types';
import { call } from '../api/client';
import { renderCard, renderEmpty, renderError, renderLoading, renderTable, el, toast } from '../ui/common';
import { renderTextarea } from '../ui/forms';
import { renderMarkdown, downloadMarkdown } from '../utils/markdown';

export function renderRecords(): HTMLElement {
  const wrap = el('div');
  const evidenceTitle = renderTextarea('证据标题', '能力证据', { rows: 2 });
  const state = {
    records: [] as TrainingRecord[],
    details: {} as Record<string, { question?: Question; attempt?: Attempt & { review?: AIReview } }>,
    loading: true,
    error: null as string | null,
    filter: '',
  };

  async function load() {
    state.loading = true;
    state.error = null;
    update();
    try {
      state.records = await call((a) => a.listRecords()) ?? [];
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  async function loadDetail(record: TrainingRecord) {
    if (state.details[record.id]) return;
    const [question, attempt] = await Promise.all([
      call((a) => a.getQuestion(record.question_id)),
      call((a) => a.getAttempt(record.attempt_id)),
    ]);
    state.details[record.id] = { question: question ?? undefined, attempt: attempt ?? undefined };
    update();
  }

  async function markEvidence(record: TrainingRecord) {
    const title = evidenceTitle.textarea.value.trim() || '能力证据';
    await call((a) => a.createEvidence({
      training_record_id: record.id,
      title,
      content: record.summary ?? '',
      can_be_resume_line: true,
    }));
    toast('已标记为证据');
    load();
  }

  function exportMarkdown(record: TrainingRecord) {
    const d = state.details[record.id];
    const lines = [
      `# ${d?.question?.stem ?? '训练记录'}`,
      '',
      '## 原始答案',
      d?.attempt?.answer_text ?? '',
      '',
      '## AI 讲评',
      `- 评分：${d?.attempt?.review?.score ?? '-'}`,
      `- 错因：${d?.attempt?.review?.mistake_reason ?? '-'}`,
      `- 建议：${d?.attempt?.review?.suggestion ?? '-'}`,
    ];
    downloadMarkdown(`record-${record.id}.md`, lines.join('\n'));
  }

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [el('h1', {}, ['训练记录']), el('p', {}, ['历史作答、讲评、证据和简历语句候选。'])]),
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

    const filtered = state.records.filter((r) => r.summary?.includes(state.filter));

    const listBody = el('div', { className: 'card-body' });
    if (filtered.length === 0) {
      listBody.append(renderEmpty('暂无记录'));
    } else {
      const headers = ['日期', '题目', '分数', '证据'];
      const rows = filtered.map((r) => {
        const date = r.created_at.slice(5, 10);
        const d = state.details[r.id];
        return [
          date,
          d?.question?.stem ?? r.summary ?? '—',
          String(d?.attempt?.review?.score ?? r.summary?.match(/\d+/)?.[0] ?? '—'),
          r.evidence_flag ? '是' : '否',
        ];
      });
      const table = renderTable(headers, rows, (idx) => {
        loadDetail(filtered[idx]);
      });
      listBody.append(table);
    }

    const detailBody = el('div', { className: 'card-body' });
    const selected = filtered[0];
    if (!selected) {
      detailBody.append(renderEmpty('选择一条记录'));
    } else {
      loadDetail(selected);
      const d = state.details[selected.id];
      detailBody.append(
        el('div', { className: 'section' }, [
          el('strong', {}, ['原始答案']),
          el('div', { className: 'box big-box markdown-body' }, [el('div', { innerHTML: renderMarkdown(d?.attempt?.answer_text ?? '') })])
        ]),
        el('div', { className: 'section' }, [
          el('strong', {}, ['AI 讲评']),
          el('div', { className: 'box big-box' }, [
            el('div', {}, [`评分：${d?.attempt?.review?.score ?? '-'}`]),
            el('div', {}, [`错因：${d?.attempt?.review?.mistake_reason ?? '-'}`]),
            el('div', {}, [`建议：${d?.attempt?.review?.suggestion ?? '-'}`]),
          ]),
        ]),
        evidenceTitle.row,
        el('div', { className: 'btn-row' }, [
          el('button', { className: 'btn primary' }, ['标记为证据']),
          el('button', { className: 'btn' }, ['导出 Markdown']),
        ])
      );
      const markBtn = detailBody.querySelectorAll('button')[0];
      const exportBtn = detailBody.querySelectorAll('button')[1];
      markBtn.addEventListener('click', () => markEvidence(selected));
      exportBtn.addEventListener('click', () => exportMarkdown(selected));
    }

    const grid = el('div', { className: 'grid-2' }, [
      renderCard('历史记录列表', listBody, el('span', { className: 'tag' }, ['可筛选'])),
      renderCard('记录详情', detailBody),
    ]);
    wrap.append(grid);
  }

  load();
  return wrap;
}
