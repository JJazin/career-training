import type { Course } from '../types';
import { call } from '../api/client';
import { navigate } from '../router';
import { setCurrentCourse } from '../store/appStore';
import { renderCard, renderEmpty, renderError, renderLoading, renderTable, el, toast } from '../ui/common';
import { renderInput, renderSelect, renderTextarea } from '../ui/forms';

export function pickCourseForAction(selectedCourse: Course | null, active: Course[]): Course | null {
  return selectedCourse ?? active[0] ?? null;
}

export function renderCourses(): HTMLElement {
  const wrap = el('div');
  const state = { data: [] as Course[], loading: true, error: null as string | null };
  let selectedCourse: Course | null = null;

  async function load() {
    state.loading = true;
    state.error = null;
    update();
    try {
      state.data = (await call((a) => a.listCourses())) ?? [];
    } catch (e) {
      state.error = e instanceof Error ? e.message : '加载失败';
    } finally {
      state.loading = false;
    }
    update();
  }

  async function createCourse(name: string, sourceType: string) {
    await call((a) => a.createCourse({ name, source_type: sourceType as any }));
    toast('课程创建成功');
    load();
  }

  async function archiveCourse(course: Course) {
    await call((a) => a.archiveCourse(course.id));
    toast('课程已归档');
    load();
  }

  async function updateCourse(course: Course, patch: Partial<Course>) {
    await call((a) => a.updateCourse(course.id, patch as any));
    toast('课程已更新');
    load();
  }

  function importCourse(course: Course) {
    const path = importPathField.textarea.value.trim();
    if (!path) return;
    call((a) => a.importCourse(course.id, { source_path: path }))
      .then(() => toast('课程导入信息已保存'))
      .then(load);
  }

  function renderCourseActions(course: Course) {
    const actions = el('div', { className: 'btn-row' });
    const editBtn = el('button', { className: 'btn' }, ['编辑']);
    const archiveBtn = el('button', { className: 'btn danger' }, ['归档']);
    const importBtn = el('button', { className: 'btn' }, ['导入']);

    editBtn.addEventListener('click', (event) => {
      event.stopPropagation();
      const name = courseNameField.textarea.value.trim();
      if (name) updateCourse(course, { name });
    });
    archiveBtn.addEventListener('click', (event) => {
      event.stopPropagation();
      if (confirm(`归档课程「${course.name}」？`)) archiveCourse(course);
    });
    importBtn.addEventListener('click', (event) => {
      event.stopPropagation();
      importCourse(course);
    });

    actions.append(editBtn, archiveBtn, importBtn);
    return actions;
  }

  function showCreateForm() {
    const overlay = el('div', { className: 'dialog-overlay' });
    const dialog = el('div', { className: 'dialog' });
    const head = el('div', { className: 'dialog-head' }, [el('h3', {}, ['新建课程'])]);
    const body = el('div', { className: 'dialog-body' });
    const nameField = renderInput('课程名', '', { placeholder: '例如：网络协议' });
    const sourceField = renderSelect('来源', [
      { value: 'manual', label: '手动录入' },
      { value: 'url', label: '课程 URL' },
      { value: 'markdown', label: '本地 Markdown' },
    ], 'manual');
    const actions = el('div', { className: 'btn-row' });
    const cancel = el('button', { className: 'btn' }, ['取消']);
    const ok = el('button', { className: 'btn primary' }, ['创建']);
    cancel.addEventListener('click', () => overlay.remove());
    ok.addEventListener('click', async () => {
      await createCourse(nameField.input.value, sourceField.select.value);
      overlay.remove();
    });
    actions.append(cancel, ok);
    body.append(nameField.row, sourceField.row, actions);
    dialog.append(head, body);
    overlay.append(dialog);
    document.body.append(overlay);
  }

  const courseNameField = renderTextarea('课程名', '', { rows: 2 });
  const importPathField = renderTextarea('Markdown 文件路径', '', { rows: 2 });

  function update() {
    wrap.innerHTML = '';
    wrap.append(
      el('div', { className: 'page-title' }, [
        el('div', {}, [el('h1', {}, ['课程库']), el('p', {}, ['管理课程入口、来源和进度。'])]),
        el('div', { className: 'btn-row' }, [
          el('button', { className: 'btn' }, ['导入课程']),
          el('button', { className: 'btn primary' }, ['新建课程']),
        ]),
      ])
    );
    const [importBtn, createBtn] = Array.from(wrap.querySelectorAll('button'));
    importBtn.addEventListener('click', () => {
      const selected = pickCourseForAction(selectedCourse, state.data.filter((c) => c.status !== 'archived'));
      if (!selected) return;
      importCourse(selected);
    });
    createBtn.addEventListener('click', showCreateForm);

    if (state.loading) {
      wrap.append(renderLoading());
      return;
    }
    if (state.error) {
      wrap.append(renderError(state.error, load));
      return;
    }

    const active = state.data.filter((c) => c.status !== 'archived');
    const listBody = el('div', { className: 'card-body' });
    if (active.length === 0) {
      listBody.append(renderEmpty('暂无课程', { label: '创建课程', onClick: showCreateForm }));
    } else {
      const headers = ['课程', '状态', '来源', '进度', '操作'];
      const rows = active.map((c) => [
        c.name,
        c.status === 'active' ? '进行中' : '待开始',
        c.source_type === 'manual' ? '手动录入' : c.source_type === 'url' ? 'URL' : 'Markdown',
        `${c.status === 'archived' ? 0 : 1}`,
        renderCourseActions(c),
      ]);
      const table = renderTable(headers, rows, (idx) => {
        const course = active[idx];
        selectedCourse = course;
        setCurrentCourse(course);
        navigate('course-detail', { course_id: course.id });
        update();
      });
      listBody.append(table);
    }

    const summaryBody = el('div', { className: 'card-body' });
    summaryBody.append(
      el('div', { className: 'section' }, [
        el('strong', {}, [`当前选中：${selectedCourse?.name ?? '未选择'}`]),
        el('div', { className: 'muted' }, [selectedCourse ? '可对当前行执行编辑、归档和导入。' : '点击列表中的课程查看详情']),
      ]),
      courseNameField.row,
      importPathField.row
    );

    const grid = el('div', { className: 'grid-2' }, [
      renderCard('课程列表', listBody),
      renderCard('课程摘要', summaryBody),
    ]);
    wrap.append(grid);
  }

  load();
  return wrap;
}
