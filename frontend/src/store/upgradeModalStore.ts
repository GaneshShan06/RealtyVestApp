import { create } from 'zustand';

interface UpgradeModalStore {
  isOpen:  boolean;
  /** Human-readable name of the feature that triggered the gate */
  trigger: string;
  open:  (trigger: string) => void;
  close: () => void;
}

export const useUpgradeModalStore = create<UpgradeModalStore>()((set) => ({
  isOpen:  false,
  trigger: '',
  open:  (trigger) => set({ isOpen: true,  trigger }),
  close: ()         => set({ isOpen: false, trigger: '' }),
}));
