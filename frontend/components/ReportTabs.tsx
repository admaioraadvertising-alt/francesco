"use client";

import { useState } from "react";
import FindingList from "./FindingList";
import ScoreCard from "./ScoreCard";
import type { Competitor, ResearchReport } from "@/lib/types";

const TABS = [
  "Overview",
  "Company",
  "Competitors",
  "Audience",
  "Market",
  "Offers",
  "Campaign Ideas",
  "Sources",
] as const;

type Tab = (typeof TABS)[number];

function RankedIdeas({ title, ideas }: { title: string; ideas: ResearchReport["offer"]["offer_angles"] }) {
  return (
    <div className="card p-5">
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      {ideas.length === 0 ? (
        <p className="mt-2 text-sm text-muted">Insufficient evidence available.</p>
      ) : (
        <ol className="mt-2 space-y-3">
          {[...ideas]
            .sort((a, b) => a.rank - b.rank)
            .map((idea) => (
              <li key={idea.rank} className="border-b border-line pb-3 last:border-b-0">
                <div className="flex items-center gap-2">
                  <span className="badge bg-brand-100 text-brand-700">#{idea.rank}</span>
                  <span className="text-sm font-medium text-ink">{idea.title}</span>
                  <span className="text-xs text-muted">({idea.confidence} confidence)</span>
                </div>
                <p className="mt-1 text-sm text-ink">{idea.description}</p>
                <p className="mt-1 text-xs text-muted">Why: {idea.rationale}</p>
              </li>
            ))}
        </ol>
      )}
    </div>
  );
}

function CompetitorCard({ competitor }: { competitor: Competitor }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="card p-5">
      <button className="flex w-full items-center justify-between text-left" onClick={() => setOpen(!open)}>
        <div>
          <h3 className="text-sm font-semibold text-ink">{competitor.name}</h3>
          <p className="text-xs text-muted">
            {[competitor.location, competitor.website].filter(Boolean).join(" · ") || "No details found"}
          </p>
        </div>
        <span className="text-muted">{open ? "−" : "+"}</span>
      </button>
      {open && (
        <div className="mt-4 space-y-4">
          <FindingList title="Services" findings={competitor.services} />
          <FindingList title="Positioning" findings={competitor.positioning} />
          <FindingList title="Main Offer" findings={competitor.main_offer} />
          <FindingList title="Messaging" findings={competitor.messaging} />
          <FindingList title="Calls to Action" findings={competitor.cta} />
          <FindingList title="Content Strategy" findings={competitor.content_strategy} />
          <FindingList title="Advertising Angles" findings={competitor.advertising_angles} />
          <FindingList title="Strengths" findings={competitor.strengths} />
          <FindingList title="Weaknesses" findings={competitor.weaknesses} />
          <FindingList title="Differentiation Opportunities" findings={competitor.differentiation_opportunities} />
        </div>
      )}
    </div>
  );
}

export default function ReportTabs({ report }: { report: ResearchReport }) {
  const [tab, setTab] = useState<Tab>("Overview");

  return (
    <div>
      <div className="flex gap-1 overflow-x-auto border-b border-line">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium transition-colors ${
              tab === t ? "border-brand-500 text-brand-600" : "border-transparent text-muted hover:text-ink"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="mt-5 space-y-5">
        {tab === "Overview" && (
          <>
            <div className="card p-6">
              <h2 className="text-sm font-semibold text-ink">Executive Summary</h2>
              <p className="mt-2 whitespace-pre-line text-sm text-ink">{report.executive_summary}</p>
            </div>
            <ScoreCard score={report.ama_score} />
            <div className="card p-6">
              <h2 className="text-sm font-semibold text-ink">Strategic Recommendations</h2>
              <div className="mt-3 space-y-3">
                {[report.recommendations.priority_1, report.recommendations.priority_2, report.recommendations.priority_3].map(
                  (p) => (
                    <div key={p.rank} className="border-b border-line pb-3 last:border-b-0">
                      <div className="flex items-center gap-2">
                        <span className="badge bg-brand-100 text-brand-700">Priority {p.rank}</span>
                        <span className="text-sm font-medium text-ink">{p.title}</span>
                      </div>
                      <p className="mt-1 text-sm text-ink">{p.description}</p>
                      <p className="mt-1 text-xs text-muted">Why: {p.rationale}</p>
                    </div>
                  )
                )}
              </div>
              {report.recommendations.risks_requiring_human_review.length > 0 && (
                <div className="mt-4 rounded-lg bg-amber-50 p-3">
                  <p className="text-xs font-medium text-amber-800">Risks requiring human review</p>
                  <ul className="mt-1 list-disc pl-4 text-xs text-amber-800">
                    {report.recommendations.risks_requiring_human_review.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </>
        )}

        {tab === "Company" && (
          <div className="space-y-4">
            <FindingList title="What They Do" findings={report.company_analysis.what_they_do} />
            <FindingList title="Services" findings={report.company_analysis.services} />
            <FindingList title="Locations" findings={report.company_analysis.locations} />
            <FindingList title="Positioning" findings={report.company_analysis.positioning} />
            <FindingList title="Value Proposition" findings={report.company_analysis.value_proposition} />
            <FindingList title="Pricing" findings={report.company_analysis.pricing} />
            <FindingList title="Target Audience" findings={report.company_analysis.target_audience} />
            <FindingList title="Trust Signals" findings={report.company_analysis.trust_signals} />
            <FindingList title="Testimonials" findings={report.company_analysis.testimonials} />
            <FindingList title="Website Strengths" findings={report.company_analysis.website_strengths} />
            <FindingList title="Website Weaknesses" findings={report.company_analysis.website_weaknesses} />
            <FindingList title="Calls to Action" findings={report.company_analysis.calls_to_action} />
            <FindingList title="Brand Messaging" findings={report.company_analysis.brand_messaging} />
            <FindingList title="Current Messaging Summary" findings={report.messaging.current_messaging_summary} />
            <FindingList title="Messaging Gaps Identified" findings={report.messaging.gaps_identified} />
          </div>
        )}

        {tab === "Competitors" && (
          <div className="space-y-4">
            {report.competitors.length === 0 ? (
              <div className="card p-6 text-sm text-muted">No competitors identified yet.</div>
            ) : (
              report.competitors.map((c) => <CompetitorCard key={c.name} competitor={c} />)
            )}
          </div>
        )}

        {tab === "Audience" && (
          <div className="space-y-4">
            <FindingList title="Primary Audience" findings={report.audience.primary_audience} />
            <FindingList title="Secondary Audience" findings={report.audience.secondary_audience} />
            <FindingList title="Pain Points" findings={report.audience.pain_points} />
            <FindingList title="Desired Outcomes" findings={report.audience.desired_outcomes} />
            <FindingList title="Fears" findings={report.audience.fears} />
            <FindingList title="Frustrations" findings={report.audience.frustrations} />
            <FindingList title="Objections" findings={report.audience.objections} />
            <FindingList title="Buying Triggers" findings={report.audience.buying_triggers} />
            <FindingList title="Common Questions" findings={report.audience.common_questions} />
            <FindingList title="Decision-Making Factors" findings={report.audience.decision_factors} />
            <FindingList title="Emotional Motivations" findings={report.audience.emotional_motivations} />
            <FindingList title="Language Used" findings={report.audience.language_used} />
            <FindingList title="Trust Requirements" findings={report.audience.trust_requirements} />
          </div>
        )}

        {tab === "Market" && (
          <div className="space-y-4">
            <FindingList title="Current Market" findings={report.market.current_market} />
            <FindingList title="Major Trends" findings={report.market.major_trends} />
            <FindingList title="Customer Expectations" findings={report.market.customer_expectations} />
            <FindingList title="Opportunities" findings={report.market.opportunities} />
            <FindingList title="Threats" findings={report.market.threats} />
            <FindingList title="Competitive Intensity" findings={report.market.competitive_intensity} />
            <FindingList title="Market Gaps" findings={report.market.market_gaps} />
            <FindingList title="Emerging Changes" findings={report.market.emerging_changes} />
            <FindingList title="Relevant Regulation" findings={report.market.relevant_regulation} />
          </div>
        )}

        {tab === "Offers" && (
          <div className="space-y-4">
            <div className="card p-5">
              <h3 className="text-sm font-semibold text-ink">Current Offer Assessment</h3>
              <ul className="mt-2">
                {Object.entries(report.offer.assessment).map(([key, finding]) => (
                  <li key={key} className="border-b border-line py-2 last:border-b-0">
                    <p className="text-xs font-medium uppercase tracking-wide text-muted">
                      {key.replace(/_/g, " ")}
                    </p>
                    <p className="mt-0.5 text-sm text-ink">{finding.statement}</p>
                  </li>
                ))}
              </ul>
            </div>
            <RankedIdeas title="Offer Angles (ranked, not auto-selected)" ideas={report.offer.offer_angles} />
            <RankedIdeas title="Lead Magnet Concepts" ideas={report.offer.lead_magnet_ideas} />
            <div className="card p-5">
              <h3 className="text-sm font-semibold text-ink">Marketing Channel Opportunities</h3>
              {report.marketing.channels.length === 0 ? (
                <p className="mt-2 text-sm text-muted">Insufficient evidence available.</p>
              ) : (
                <ul className="mt-2 space-y-3">
                  {report.marketing.channels.map((c) => (
                    <li key={c.channel} className="border-b border-line pb-3 last:border-b-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-ink">{c.channel}</span>
                        <span className="text-xs text-muted">({c.relevance} relevance)</span>
                      </div>
                      <p className="mt-1 text-sm text-ink">{c.rationale}</p>
                      {c.recommended_actions.length > 0 && (
                        <ul className="mt-1 list-disc pl-4 text-xs text-muted">
                          {c.recommended_actions.map((a, i) => (
                            <li key={i}>{a}</li>
                          ))}
                        </ul>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {tab === "Campaign Ideas" && (
          <div className="space-y-4">
            <RankedIdeas title="Direct Response Campaign Ideas" ideas={report.offer.campaign_ideas} />
          </div>
        )}

        {tab === "Sources" && (
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-ink">All Sources</h3>
            {report.sources.length === 0 ? (
              <p className="mt-2 text-sm text-muted">No external sources were retained for this report.</p>
            ) : (
              <ul className="mt-2 divide-y divide-line">
                {report.sources.map((s, i) => (
                  <li key={i} className="py-3">
                    <a href={s.url} target="_blank" rel="noreferrer" className="text-sm font-medium text-brand-600 hover:underline">
                      {s.title || s.url}
                    </a>
                    <p className="mt-0.5 text-xs text-muted">{s.finding}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      Accessed {new Date(s.date_accessed).toLocaleDateString()}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
