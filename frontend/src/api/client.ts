import type { Adapter, ApiResponse } from '../types';
import { mockAdapter } from './mockAdapter';
import { realAdapter } from './realAdapter';
import { getState } from '../store/appStore';

const useReal = import.meta.env.VITE_USE_REAL_API === '1';
let adapter: Adapter = useReal ? realAdapter : mockAdapter;

export function setAdapter(a: Adapter) {
  adapter = a;
}

export function getAdapter(): Adapter {
  return adapter;
}

export async function call<T>(fn: (adapter: Adapter) => Promise<ApiResponse<T>>, opts?: { onError?: (err: string) => void }): Promise<T | null> {
  const res = await fn(adapter);
  if (!res.success) {
    const msg = res.error?.message ?? '请求失败';
    opts?.onError?.(msg);
    throw new Error(msg);
  }
  return res.data as T;
}

export function buildQueryState<T>() {
  return {
    data: null as T | null,
    loading: false,
    error: null as string | null,
  };
}

export async function query<T>(state: { data: T | null; loading: boolean; error: string | null }, fn: (adapter: Adapter) => Promise<ApiResponse<T>>, onUpdate: () => void) {
  state.loading = true;
  state.error = null;
  onUpdate();
  try {
    const res = await fn(adapter);
    if (res.success) {
      state.data = res.data as T;
    } else {
      state.error = res.error?.message ?? '加载失败';
    }
  } catch (e) {
    state.error = e instanceof Error ? e.message : '加载失败';
  } finally {
    state.loading = false;
  }
  onUpdate();
}

export function providerHeader() {
  return { 'X-Agent-Provider': getState().provider };
}

export { mockAdapter };
export { realAdapter } from './realAdapter';
