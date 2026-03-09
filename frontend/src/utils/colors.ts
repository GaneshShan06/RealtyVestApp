/**
 * Design token constants — kept in sync with index.css @theme block and CLAUDE.md.
 * Use these in inline styles or when Tailwind class names aren't sufficient.
 */

export const COLORS = {
  navy:           '#1F4981',
  navyDark:       '#152F54',
  navyLight:      '#2A5FA5',
  white:          '#FFFFFF',
  gold:           '#C5A572',
  goldLight:      '#D4BB8A',
  background:     '#F8F9FA',
  surface:        '#FFFFFF',
  textPrimary:    '#1A1A2E',
  textSecondary:  '#6B7280',
  helperText:     '#9CA3AF',
  error:          '#DC2626',
  warning:        '#F59E0B',
  success:        '#16A34A',
  info:           '#3B82F6',
  border:         '#E5E7EB',
  rowShading:     '#F2F2F2',
  inputBlue:      '#0000FF',
  formulaBlack:   '#000000',
  linkGreen:      '#008000',
} as const;

export type ColorKey = keyof typeof COLORS;
