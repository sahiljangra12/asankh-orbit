export const TOPICS = [
  { id: 'population', name: 'Population and demographics', short: 'Population', q: 'How many people live where, and how fast is that changing?', lead: 'population-total', map: 'population-growth' },
  { id: 'economy', name: 'Economy', short: 'Economy', q: 'How large are economies, how fast do they grow, and how do they trade?', lead: 'gdp-per-capita-ppp', map: 'gdp-per-capita-ppp' },
  { id: 'poverty', name: 'Poverty and inequality', short: 'Poverty', q: 'Who lives in poverty, and how is income shared?', lead: 'poverty-extreme', map: 'gini-index' },
  { id: 'education', name: 'Education', short: 'Education', q: 'Who goes to school, for how long, and who pays for it?', lead: 'mean-schooling', map: 'mean-schooling' },
  { id: 'health', name: 'Health', short: 'Health', q: 'How long do people live, and what care can they reach?', lead: 'life-expectancy', map: 'life-expectancy' },
  { id: 'climate', name: 'Climate and environment', short: 'Climate', q: 'Where do emissions come from, and what state are air, forests and water in?', lead: 'co2-per-capita', map: 'co2-per-capita' },
  { id: 'energy', name: 'Energy', short: 'Energy', q: 'Who has power, how is it produced, and how clean is it?', lead: 'electricity-access', map: 'renewable-electricity-share' },
  { id: 'technology', name: 'Technology', short: 'Technology', q: 'How far have the internet and mobile networks spread?', lead: 'internet-users', map: 'internet-users' },
  { id: 'employment', name: 'Employment', short: 'Employment', q: 'Who has work, who is looking, and in which sectors?', lead: 'unemployment', map: 'unemployment' },
  { id: 'agriculture', name: 'Agriculture and food', short: 'Agriculture', q: 'How much do fields yield, and who still goes hungry?', lead: 'undernourishment', map: 'cereal-yield' },
  { id: 'infrastructure', name: 'Infrastructure', short: 'Infrastructure', q: 'Who has safe water, sanitation, power and transport links?', lead: 'sanitation-basic', map: 'sanitation-basic' },
  { id: 'governance', name: 'Governance and development', short: 'Governance', q: 'How do public spending, representation and human development compare?', lead: 'hdi', map: 'hdi' },
  { id: 'innovation', name: 'Science and innovation', short: 'Innovation', q: 'Who invests in research, and what comes out of it?', lead: 'researchers', map: 'researchers' },
  { id: 'cities', name: 'Cities and urbanization', short: 'Cities', q: 'How quickly are countries becoming urban, and what services do city residents have?', lead: 'urban-population-share', map: 'urban-population-share' },
] as const;
export const NAV = [['Explore', 'explore/'], ['Countries', 'countries/'], ['Compare', 'compare/'], ['Data Library', 'datasets/'], ['Chart Studio', 'chart-studio/'], ['Research', 'research/'], ['Methodology', 'methodology/'], ['About', 'about/']] as const;
export const MORE = [['Ask a question', 'ask/'], ['Statistics lab', 'lab/'], ['Topics', 'topics/'], ['Regions', 'regions/'], ['Cities', 'cities/'], ['Global indicators', 'indicators/'], ['Research calendar', 'calendar/'], ['My workspace', 'workspace/']] as const;
export const DATA = [['Data sources', 'sources/'], ['Data dictionary', 'dictionary/'], ['Downloads and API', 'downloads/'], ['Updates', 'updates/'], ['Corrections', 'corrections/']] as const;
export const HELP = [['Help', 'help/'], ['Accessibility', 'accessibility/'], ['Privacy', 'privacy/'], ['Image credits', 'images/'], ['Brand', 'brand/']] as const;
export const REPO = 'https://github.com/sahiljangra12/asankh-orbit';
const B = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const url = (p = '') => B + p.replace(/^\//, '');
export const topicName = (id: string) => TOPICS.find(t => t.id === id)?.name ?? id;
