import type { Module, Question } from '../types';
import { call } from '../api/client';
import { renderError, el, toast } from '../ui/common';
import { renderInput, renderSelect, renderTextarea } from '../ui/forms';

export function renderGeneratePanel(courseId: string, module: Module, onClose: () => void): HTMLElement {
  const overlay = el('div', { className: 'dialog-overlay' });
  const dialog = el('div', { className: 'dialog' });
  const head = el('div', { className: 'dialog-head' }, [
    el('h3', {}, [`生成题目：${module.title}`]),
    el('button', { className: 'btn' }, ['关闭']),
  ]);
  head.querySelector('button')!.addEventListener('click', () => {
    overlay.remove();
    onClose();
  });

  const body = el('div', { className: 'dialog-body' });
  const left = el('div', { className: 'section' });
  const countField = renderInput('数量', '2', { type: 'number' });
  const diffField = renderSelect('难度', [
    { value: 'easy', label: '简单' },
    { value: 'medium', label: '中等' },
    { value: 'hard', label: '困难' },
  ], 'medium');
  const typeField = renderSelect('题型', [
    { value: 'short_answer', label: '简答题' },
    { value: 'scenario', label: '场景分析' },
    { value: 'interview', label: '面试向' },
  ], 'short_answer');
  const generateBtn = el('button', { className: 'btn primary' }, ['开始生成']);
  left.append(countField.row, diffField.row, typeField.row, generateBtn);

  const preview = el('div');
  let drafts: Question[] = [];
  let selected: Question | null = null;

  function renderPreview() {
    preview.innerHTML = '';
    if (drafts.length === 0) {
      preview.append(el('div', { className: 'empty' }, ['点击开始生成题目']));
      return;
    }
    drafts.forEach((q, idx) => {
      const box = el('div', { className: 'box' }, [
        el('strong', {}, [`题目 ${idx + 1}`]),
        el('div', { className: 'muted' }, [q.stem]),
        el('div', { className: 'btn-row', style: 'margin-top:8px;' }, [
          el('button', { className: 'btn' }, ['编辑']),
          el('button', { className: 'btn danger' }, ['删除']),
        ]),
      ]);
      const editBtn = box.querySelectorAll('button')[0];
      const delBtn = box.querySelectorAll('button')[1];
      editBtn.addEventListener('click', () => {
        selected = q;
        renderEditor();
      });
      delBtn.addEventListener('click', () => {
        drafts = drafts.filter((x) => x.id !== q.id);
        renderPreview();
      });
      preview.append(box);
    });
  }

  const editor = el('div', { className: 'section' });
  function renderEditor() {
    editor.innerHTML = '';
    if (!selected) {
      editor.append(el('div', { className: 'muted' }, ['选择左侧题目进行编辑']));
      return;
    }
    const stemField = renderTextarea('题面', selected.stem, { rows: 3 });
    const ansField = renderTextarea('参考答案', selected.reference_answer, { rows: 3 });
    const rubField = renderTextarea('评分要点', selected.scoring_rubric, { rows: 3 });
    const saveBtn = el('button', { className: 'btn primary' }, ['保存修改']);
    saveBtn.addEventListener('click', async () => {
      const target = selected;
      if (!target) return;
      await call((a) => a.updateQuestion(target.id, {
        stem: stemField.textarea.value,
        reference_answer: ansField.textarea.value,
        scoring_rubric: rubField.textarea.value,
      }));
      target.stem = stemField.textarea.value;
      target.reference_answer = ansField.textarea.value;
      target.scoring_rubric = rubField.textarea.value;
      toast('修改已保存');
      renderPreview();
    });
    const publishBtn = el('button', { className: 'btn primary' }, ['确认入库']);
    publishBtn.addEventListener('click', async () => {
      const target = selected;
      if (!target) return;
      await call((a) => a.publishQuestion(target.id));
      toast('题目已入库');
      drafts = drafts.filter((x) => x.id !== target.id);
      selected = null;
      renderPreview();
      renderEditor();
    });
    editor.append(stemField.row, ansField.row, rubField.row, saveBtn, publishBtn);
  }

  const genButton = generateBtn as HTMLButtonElement;
  genButton.addEventListener('click', async () => {
    genButton.disabled = true;
    genButton.textContent = '生成中...';
    try {
      const result = await call((a) => a.generateQuestions(courseId, {
        module_id: module.id,
        difficulty: diffField.select.value as any,
        question_type: [typeField.select.value as any],
        count: Number(countField.input.value) || 2,
      }));
      drafts = result ?? [];
      renderPreview();
    } catch (e) {
      preview.innerHTML = '';
      preview.append(renderError(e instanceof Error ? e.message : '生成失败', () => renderPreview()));
    } finally {
      genButton.disabled = false;
      genButton.textContent = '开始生成';
    }
  });

  const grid = el('div', { className: 'grid-3' }, [left, preview, editor]);
  body.append(grid);
  dialog.append(head, body);
  overlay.append(dialog);

  renderPreview();
  renderEditor();

  return overlay;
}
