import { describe, expect, it } from 'vitest';
import { pickCourseForAction } from '../src/pages/courses';

describe('pickCourseForAction', () => {
  it('prefers selected course over active list', () => {
    expect(
      pickCourseForAction(
        { id: 'selected', name: '选中', source_type: 'manual', status: 'draft', created_at: '', updated_at: '' },
        [{ id: 'active', name: '当前', source_type: 'manual', status: 'draft', created_at: '', updated_at: '' }],
      )?.id,
    ).toBe('selected');
  });

  it('falls back to first active course', () => {
    expect(
      pickCourseForAction(null, [
        { id: 'active', name: '当前', source_type: 'manual', status: 'draft', created_at: '', updated_at: '' },
      ])?.id,
    ).toBe('active');
  });

  it('returns null when no course is available', () => {
    expect(pickCourseForAction(null, [])).toBeNull();
  });
});
