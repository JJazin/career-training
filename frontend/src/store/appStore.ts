import type { Course } from '../types';

type Listener = () => void;

interface State {
  currentCourse: Course | null;
  provider: string;
  saveStatus: 'synced' | 'saving' | 'error';
  toast: string | null;
}

const state: State = {
  currentCourse: null,
  provider: 'claude-codex',
  saveStatus: 'synced',
  toast: null,
};

const listeners = new Set<Listener>();

export function subscribe(fn: Listener) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function notify() {
  listeners.forEach((fn) => fn());
}

export function getState() {
  return { ...state };
}

export function setCurrentCourse(course: Course | null) {
  state.currentCourse = course;
  notify();
}

export function setProvider(provider: string) {
  state.provider = provider;
  notify();
}

export function setSaveStatus(status: State['saveStatus']) {
  state.saveStatus = status;
  notify();
}

export function showToast(message: string, duration = 2000) {
  state.toast = message;
  notify();
  setTimeout(() => {
    state.toast = null;
    notify();
  }, duration);
}
