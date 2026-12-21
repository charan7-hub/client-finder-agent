export function matchesLeadSearch(
  lead: {company: string; contact: string; industry: string},
  query: string
) {
  return [lead.company, lead.contact, lead.industry]
    .join(" ").toLowerCase().includes(query.trim().toLowerCase());
}
