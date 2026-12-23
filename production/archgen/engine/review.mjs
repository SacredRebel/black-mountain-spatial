// The gate between a design and a shared world. A person decides; the decision names the exact files it covers.
// Changing one byte of a model after approval makes the approval void, and there is no switch that skips this.
export const STATES = ['draft', 'in-review', 'changes-requested', 'approved', 'withdrawn'];
const SHA = /^[0-9a-f]{64}$/;
/** Returns [] when `review` really approves these files, otherwise the reasons it does not. files: {role: sha256} */
export function approvalProblems(review, files, reviewers) {
  const e = []; if (!review || review.schema !== 'lemuria-arch-review/1') return ['There is no review record.'];
  if (review.state !== 'approved') return [`The review state is “${review.state}”, not “approved”.`];
  if (!reviewers?.includes(review.reviewer)) e.push('The reviewer is not on the list of people who may approve buildings.');
  if (/bot|claude|codex|gpt|agent|\bai\b/i.test(review.reviewer ?? '')) e.push('Only a person can approve a building.');
  if (!/^https:\/\/github\.com\/SacredRebel\/[\w.-]+\/(issues|pull)\/\d+#(issuecomment|pullrequestreview)-\d+$/.test(review.evidence ?? '')) e.push('The approval has no link to the comment where the reviewer gave it.');
  if (!/^\d{4}-\d{2}-\d{2}/.test(review.date ?? '')) e.push('The approval has no date.');
  if (review.understood?.professional_review_required !== true) e.push('The reviewer has not confirmed that this is a concept that still needs professional verification.');
  const roles = Object.keys(files); if (!roles.length) e.push('No files were given to check.'); for (const r of roles) if (!SHA.test(files[r]) || review.files?.[r] !== files[r]) e.push(`The approval does not cover this version of ${r}.`); return e;
}
export const mayPublish = (review, files, reviewers) => approvalProblems(review, files, reviewers).length === 0;
export function newReview(id, files) { return {schema: 'lemuria-arch-review/1', creation: id, state: 'in-review', reviewer: null, date: null, evidence: null, files, understood: {professional_review_required: null}, comments: []}; }
