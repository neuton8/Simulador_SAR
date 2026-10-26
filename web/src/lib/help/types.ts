/** One field, or one badge, explained in a "?" help window. */
export interface FieldHelp {
  /** Name as the page shows it, with its unit; inline LaTeX between `$` signs. */
  label: string;
  /** What it represents and what changing it does; inline LaTeX between `$` signs. */
  text: string;
  /** Display equation shown after the text. */
  equation?: string;
}

/** Contents of a "?" help window that explains a panel section or a derived value. */
export interface HelpContent {
  /** What the section or value is; inline LaTeX between `$` signs. */
  summary: string;
  /** Display equation shown after the summary. */
  equation?: string;
  /** Fields of the section, or meanings of the value's badges. */
  fields?: FieldHelp[];
}
