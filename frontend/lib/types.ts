// Mirrors backend/app/schemas/*.py — kept intentionally close to the
// Pydantic models so the UI can trust the shape of what it renders.

export type Confidence = "high" | "medium" | "low";
export type FindingKind = "fact" | "inference" | "recommendation";

export interface SourceRef {
  title: string;
  url: string;
  date_accessed: string;
  finding: string;
}

export interface Finding {
  statement: string;
  kind: FindingKind;
  confidence: Confidence | null;
  reason: string | null;
  sources: SourceRef[];
}

export interface RankedIdea {
  rank: number;
  title: string;
  description: string;
  rationale: string;
  confidence: Confidence;
}

export interface CompanyAnalysis {
  what_they_do: Finding[];
  services: Finding[];
  locations: Finding[];
  positioning: Finding[];
  value_proposition: Finding[];
  pricing: Finding[];
  target_audience: Finding[];
  trust_signals: Finding[];
  testimonials: Finding[];
  website_strengths: Finding[];
  website_weaknesses: Finding[];
  calls_to_action: Finding[];
  brand_messaging: Finding[];
}

export interface Competitor {
  name: string;
  website: string | null;
  location: string | null;
  services: Finding[];
  positioning: Finding[];
  main_offer: Finding[];
  messaging: Finding[];
  cta: Finding[];
  content_strategy: Finding[];
  advertising_angles: Finding[];
  strengths: Finding[];
  weaknesses: Finding[];
  differentiation_opportunities: Finding[];
}

export interface AudienceProfile {
  primary_audience: Finding[];
  secondary_audience: Finding[];
  pain_points: Finding[];
  desired_outcomes: Finding[];
  fears: Finding[];
  frustrations: Finding[];
  objections: Finding[];
  buying_triggers: Finding[];
  common_questions: Finding[];
  decision_factors: Finding[];
  emotional_motivations: Finding[];
  language_used: Finding[];
  trust_requirements: Finding[];
}

export interface MarketInsights {
  current_market: Finding[];
  major_trends: Finding[];
  customer_expectations: Finding[];
  opportunities: Finding[];
  threats: Finding[];
  competitive_intensity: Finding[];
  market_gaps: Finding[];
  emerging_changes: Finding[];
  relevant_regulation: Finding[];
}

export interface OfferAssessment {
  is_clear: Finding;
  is_specific: Finding;
  has_strong_reason_to_act: Finding;
  solves_meaningful_problem: Finding;
  has_enough_perceived_value: Finding;
  has_enough_trust: Finding;
}

export interface OfferOpportunities {
  assessment: OfferAssessment;
  offer_angles: RankedIdea[];
  lead_magnet_ideas: RankedIdea[];
  campaign_ideas: RankedIdea[];
}

export interface ChannelOpportunity {
  channel: string;
  relevance: Confidence;
  rationale: string;
  recommended_actions: string[];
}

export interface MarketingOpportunities {
  channels: ChannelOpportunity[];
}

export interface MessagingAnalysis {
  current_messaging_summary: Finding[];
  gaps_identified: Finding[];
}

export interface StrategicRecommendations {
  priority_1: RankedIdea;
  priority_2: RankedIdea;
  priority_3: RankedIdea;
  risks_requiring_human_review: string[];
}

export interface ScoreCategory {
  name: string;
  score: number;
  criteria_met: string[];
  criteria_missed: string[];
  explanation: string;
}

export interface AMAResearchScore {
  overall: number;
  categories: ScoreCategory[];
}

export type ReportStatus = "pending_review" | "approved" | "needs_more_research";

export interface ResearchReport {
  project_id: string;
  generated_at: string;
  executive_summary: string;
  company_analysis: CompanyAnalysis;
  competitors: Competitor[];
  audience: AudienceProfile;
  market: MarketInsights;
  messaging: MessagingAnalysis;
  offer: OfferOpportunities;
  marketing: MarketingOpportunities;
  recommendations: StrategicRecommendations;
  ama_score: AMAResearchScore;
  sources: SourceRef[];
  status: ReportStatus;
}

export interface ReportResponse {
  report: ResearchReport;
  ama_score: AMAResearchScore;
}

export const PROGRESS_STAGES = [
  "Understanding Business",
  "Researching Company",
  "Finding Competitors",
  "Analysing Audience",
  "Researching Market",
  "Identifying Opportunities",
  "Building Report",
] as const;

export interface ProjectSummary {
  id: string;
  company_name: string;
  industry: string | null;
  location: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectDetail extends ProjectSummary {
  website: string | null;
  services: string | null;
  target_audience: string | null;
  business_goal: string | null;
  notes: string | null;
}

export interface ResearchStatusResponse {
  project_id: string;
  run_id: string | null;
  status: string;
  current_stage: string | null;
  progress_stages: string[];
  error_message: string | null;
}

export interface UploadedFileSummary {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  source_provider: string;
  created_at: string;
  text_preview: string | null;
}

export interface ChatHistoryItem {
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface NewProjectInput {
  company_name: string;
  website?: string;
  industry?: string;
  location?: string;
  services?: string;
  target_audience?: string;
  business_goal?: string;
  notes?: string;
}
