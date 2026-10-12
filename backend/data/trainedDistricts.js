// This allowlist mirrors ai_agent/data/processed/districts.csv.
export const TRAINED_DISTRICTS = [
  { name: "Kaski", aliases: ["kaski", "pokhara"] },
  { name: "Kathmandu", aliases: ["kathmandu"] },
  { name: "Chitwan", aliases: ["chitwan", "sauraha"] },
  { name: "Lalitpur", aliases: ["lalitpur", "patan", "yala"] },
  { name: "Bhaktapur", aliases: ["bhaktapur"] },
  { name: "Mustang", aliases: ["mustang", "jomsom", "lo manthang"] },
  { name: "Ilam", aliases: ["ilam"] },
];

export const TRAINED_DISTRICT_NAMES = TRAINED_DISTRICTS.map(({ name }) => name);

const DISPLAY_PLACE_NAMES = {
  pokhara: "Pokhara",
  sauraha: "Sauraha",
  patan: "Patan",
  yala: "Yala",
  jomsom: "Jomsom",
  "lo manthang": "Lo Manthang",
};

/** Select the requested destination, ignoring place names stated as an origin. */
export const extractSupportedDestination = (message = "") => {
  const text = String(message).toLowerCase();
  const matches = TRAINED_DISTRICTS.flatMap((district) => district.aliases.map((alias) => {
    const regex = new RegExp(`\\b${alias.replaceAll(" ", "\\s+")}\\b`, "ig");
    return [...text.matchAll(regex)].map((match) => ({
      district,
      alias,
      start: match.index,
      end: match.index + match[0].length,
    }));
  })).flat().sort((a, b) => a.start - b.start || (b.end - b.start) - (a.end - a.start));

  if (!matches.length) return null;
  const nonOverlapping = matches.filter((candidate, index) =>
    !matches.slice(0, index).some((prior) => candidate.start >= prior.start && candidate.end <= prior.end),
  );
  const destinationContext = /(?:\bto|\binto|\bvisit|\bexplore|\bfor|\bgoing\s+to|\btravel(?:ing|ling)?\s+to|\bheaded\s+to)\s*$/i;
  const originContext = /\bfrom\s*$/i;
  const explicit = nonOverlapping.filter((match) =>
    destinationContext.test(text.slice(Math.max(0, match.start - 30), match.start)) &&
    !originContext.test(text.slice(Math.max(0, match.start - 10), match.start)),
  );
  const chosen = explicit.at(-1) ?? (nonOverlapping.length > 1
    ? nonOverlapping.filter((match) => !originContext.test(text.slice(Math.max(0, match.start - 10), match.start))).at(-1)
    : originContext.test(text.slice(Math.max(0, nonOverlapping[0].start - 10), nonOverlapping[0].start))
      ? null
      : nonOverlapping[0]);
  return chosen ? DISPLAY_PLACE_NAMES[chosen.alias] ?? chosen.district.name : null;
};
