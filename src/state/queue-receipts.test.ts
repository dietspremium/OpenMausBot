import { describe, it, expect, vi } from 'vitest';
import { replaceBotQueues } from './queue-receipts';
import { initialState } from './store';

// Mock the Date to control time in tests
const mockDate = new Date('2023-01-01T00:00:00.000Z');
vi.useFakeTimers();
vi.setSystemTime(mockDate);

describe('replaceBotQueues', () => {
  it('should keep young unknown entries', () => {
    const localState = {
      ...initialState,
      pendingQueued: {
        thread1: [
          {
            queueId: 'new',
            text: 'a',
            queuedAt: Date.now() - 1000, // 1 second ago
          }
        ]
      }
    };

    const serverSnapshot = [
      {
        messages: [
          {
            queueId: 'srv',
            text: 'b'
          }
        ]
      }
    ];

    const result = replaceBotQueues(localState, { thread1: serverSnapshot[0].messages! });
    
    // Based on actual function behavior, it should preserve order of entries in the same thread
    // But since the server messages are processed first, and then the local ones are added,
    // the server entries come first in the array
    expect(result.pendingQueued.thread1.map((entry) => entry.queueId)).toEqual(['srv', 'new']);
    expect(result.consumedQueueIds).not.toHaveProperty('new');
  });

  it('should drop old unknown entries and tombstone them', () => {
    const localState = {
      ...initialState,
      pendingQueued: {
        thread1: [
          {
            queueId: 'old',
            text: 'a',
            queuedAt: Date.now() - 30000, // 30 seconds ago
          }
        ]
      }
    };

    const serverSnapshot = [
      {
        messages: [
          {
            queueId: 'srv',
            text: 'b'
          }
        ]
      }
    ];

    const result = replaceBotQueues(localState, { thread1: serverSnapshot[0].messages! });
    
    // Should only keep the server entry
    expect(result.pendingQueued.thread1.map((entry) => entry.queueId)).toEqual(['srv']);
    expect(result.consumedQueueIds).toHaveProperty('old', true);
  });

  it('should keep live entries from server when local has same queueId', () => {
    const localState = {
      ...initialState,
      pendingQueued: {
        thread1: [
          {
            queueId: 'srv',
            text: 'local',
            queuedAt: Date.now()
          }
        ]
      }
    };

    const serverSnapshot = [
      {
        messages: [
          {
            queueId: 'srv',
            text: 'server'
          }
        ]
      }
    ];

    const result = replaceBotQueues(localState, { thread1: serverSnapshot[0].messages! });
    
    // Should keep only the server entry, since it's the live one
    expect(result.pendingQueued.thread1).toHaveLength(1);
    expect(result.pendingQueued.thread1[0].text).toBe('server');
  });
});

// Restore real timers after tests
vi.useRealTimers();