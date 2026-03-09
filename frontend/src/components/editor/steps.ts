import type { Step } from '../layout/ProgressStepper';

export const EDITOR_STEPS: Step[] = [
  { id: 1, label: 'Project Info',      sublabel: 'Name, location, type' },
  { id: 2, label: 'Unit Mix',          sublabel: 'Units & deposits' },
  { id: 3, label: 'Project Timing',    sublabel: 'Dates & schedule' },
  { id: 4, label: 'Development Costs', sublabel: 'Hard, soft & fees' },
  { id: 5, label: 'Financing',         sublabel: 'Loans & capital stack' },
  { id: 6, label: 'Equity Waterfall',  sublabel: 'LP/GP structure' },
  { id: 7, label: 'Sensitivity',       sublabel: 'Scenario analysis' },
  { id: 8, label: 'Review & Generate', sublabel: 'Download model' },
];
