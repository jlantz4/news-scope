"""
Analytics module for computing trends, aggregations, and identifying patterns.
"""
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    """Compute analytics and trends from analysis results."""

    def __init__(self, results: list[dict]):
        """Initialize with a list of analysis results."""
        self.results = results

    def compute_agency_stats(self) -> dict:
        """Compute statistics grouped by news agency."""
        agency_data = defaultdict(lambda: {
            "count": 0,
            "total_bias_score": 0.0,
            "total_objectivity": 0.0,
            "total_credibility": 0.0,
            "total_fallacies": 0,
            "total_sentiment": 0.0,
            "bias_severity_counts": defaultdict(int),
            "fallacy_types": defaultdict(int),
            "bias_types": defaultdict(int),
            "low_credibility_count": 0,
            "high_credibility_count": 0,
            "significant_bias_count": 0,
        })

        for result in self.results:
            agency = result.get("agency", "Unknown")
            metrics = result.get("metrics", {})
            scores = result.get("scores", {})
            flags = result.get("flags", {})
            if not isinstance(flags, dict):
                flags = {}

            agency_data[agency]["count"] += 1
            agency_data[agency]["total_bias_score"] += abs(scores.get("bias", 0))
            agency_data[agency]["total_objectivity"] += scores.get("objectivity", 0.5)
            agency_data[agency]["total_credibility"] += scores.get("credibility", 0.5)
            agency_data[agency]["total_fallacies"] += scores.get("fallacy_count", 0)
            agency_data[agency]["total_sentiment"] += scores.get("sentiment", 0)

            # Count severity levels
            severity = metrics.get("bias_severity", "none")
            agency_data[agency]["bias_severity_counts"][severity] += 1

            # Count fallacy types
            for fallacy in result.get("fallacy_types", []):
                agency_data[agency]["fallacy_types"][fallacy] += 1

            # Count bias types
            for bias_type in result.get("bias_types", []):
                agency_data[agency]["bias_types"][bias_type] += 1

            # Count flags
            if flags.get("low_credibility"):
                agency_data[agency]["low_credibility_count"] += 1
            if flags.get("high_credibility"):
                agency_data[agency]["high_credibility_count"] += 1
            if flags.get("has_significant_bias"):
                agency_data[agency]["significant_bias_count"] += 1

        # Compute averages
        stats = {}
        for agency, data in agency_data.items():
            count = data["count"]
            if count == 0:
                continue

            stats[agency] = {
                "article_count": count,
                "avg_bias_score": round(data["total_bias_score"] / count, 3),
                "avg_objectivity": round(data["total_objectivity"] / count, 3),
                "avg_credibility": round(data["total_credibility"] / count, 3),
                "avg_fallacies_per_article": round(data["total_fallacies"] / count, 2),
                "avg_sentiment": round(data["total_sentiment"] / count, 3),
                "bias_severity_distribution": dict(data["bias_severity_counts"]),
                "top_fallacy_types": dict(sorted(data["fallacy_types"].items(), key=lambda x: -x[1])[:5]),
                "top_bias_types": dict(sorted(data["bias_types"].items(), key=lambda x: -x[1])[:5]),
                "low_credibility_rate": round(data["low_credibility_count"] / count * 100, 1),
                "high_credibility_rate": round(data["high_credibility_count"] / count * 100, 1),
                "significant_bias_rate": round(data["significant_bias_count"] / count * 100, 1),
            }

        return stats

    def compute_author_stats(self) -> dict:
        """Compute statistics grouped by author."""
        author_data = defaultdict(lambda: {
            "count": 0,
            "agencies": set(),
            "total_bias_score": 0.0,
            "total_objectivity": 0.0,
            "total_credibility": 0.0,
            "total_fallacies": 0,
            "fallacy_types": defaultdict(int),
            "significant_bias_count": 0,
        })

        for result in self.results:
            author = result.get("author") or "Unknown"
            agency = result.get("agency", "Unknown")
            scores = result.get("scores", {})
            flags = result.get("flags", {})
            if not isinstance(flags, dict):
                flags = {}

            author_data[author]["count"] += 1
            author_data[author]["agencies"].add(agency)
            author_data[author]["total_bias_score"] += abs(scores.get("bias", 0))
            author_data[author]["total_objectivity"] += scores.get("objectivity", 0.5)
            author_data[author]["total_credibility"] += scores.get("credibility", 0.5)
            author_data[author]["total_fallacies"] += scores.get("fallacy_count", 0)

            for fallacy in result.get("fallacy_types", []):
                author_data[author]["fallacy_types"][fallacy] += 1

            if flags.get("has_significant_bias"):
                author_data[author]["significant_bias_count"] += 1

        # Compute stats and rank
        stats = {}
        for author, data in author_data.items():
            count = data["count"]
            if count == 0 or author == "Unknown":
                continue

            stats[author] = {
                "article_count": count,
                "agencies": list(data["agencies"]),
                "avg_bias_score": round(data["total_bias_score"] / count, 3),
                "avg_objectivity": round(data["total_objectivity"] / count, 3),
                "avg_credibility": round(data["total_credibility"] / count, 3),
                "total_fallacies": data["total_fallacies"],
                "avg_fallacies": round(data["total_fallacies"] / count, 2),
                "top_fallacy_types": dict(sorted(data["fallacy_types"].items(), key=lambda x: -x[1])[:3]),
                "significant_bias_rate": round(data["significant_bias_count"] / count * 100, 1),
            }

        return stats

    def compute_fallacy_stats(self) -> dict:
        """Compute overall fallacy statistics."""
        fallacy_counts = defaultdict(int)
        fallacy_by_agency = defaultdict(lambda: defaultdict(int))
        total_articles = len(self.results)
        articles_with_fallacies = 0

        for result in self.results:
            agency = result.get("agency", "Unknown")
            fallacy_types = result.get("fallacy_types", [])

            if fallacy_types:
                articles_with_fallacies += 1

            for fallacy in fallacy_types:
                fallacy_counts[fallacy] += 1
                fallacy_by_agency[fallacy][agency] += 1

        return {
            "total_fallacies_detected": sum(fallacy_counts.values()),
            "articles_with_fallacies": articles_with_fallacies,
            "fallacy_rate": round(articles_with_fallacies / total_articles * 100, 1) if total_articles > 0 else 0,
            "fallacy_ranking": [
                {
                    "type": fallacy,
                    "count": count,
                    "by_agency": dict(fallacy_by_agency[fallacy])
                }
                for fallacy, count in sorted(fallacy_counts.items(), key=lambda x: -x[1])
            ],
            "most_common": list(fallacy_counts.keys())[:5] if fallacy_counts else [],
        }

    def compute_bias_distribution(self) -> dict:
        """Compute bias score distribution."""
        bins = {
            "far_left": {"range": "(-1.0, -0.6]", "count": 0, "agencies": defaultdict(int)},
            "left": {"range": "(-0.6, -0.3]", "count": 0, "agencies": defaultdict(int)},
            "center_left": {"range": "(-0.3, -0.1]", "count": 0, "agencies": defaultdict(int)},
            "center": {"range": "(-0.1, 0.1]", "count": 0, "agencies": defaultdict(int)},
            "center_right": {"range": "(0.1, 0.3]", "count": 0, "agencies": defaultdict(int)},
            "right": {"range": "(0.3, 0.6]", "count": 0, "agencies": defaultdict(int)},
            "far_right": {"range": "(0.6, 1.0]", "count": 0, "agencies": defaultdict(int)},
        }

        for result in self.results:
            agency = result.get("agency", "Unknown")
            bias = result.get("scores", {}).get("bias", 0)

            if bias <= -0.6:
                bin_key = "far_left"
            elif bias <= -0.3:
                bin_key = "left"
            elif bias <= -0.1:
                bin_key = "center_left"
            elif bias <= 0.1:
                bin_key = "center"
            elif bias <= 0.3:
                bin_key = "center_right"
            elif bias <= 0.6:
                bin_key = "right"
            else:
                bin_key = "far_right"

            bins[bin_key]["count"] += 1
            bins[bin_key]["agencies"][agency] += 1

        # Convert defaultdicts to regular dicts
        for bin_data in bins.values():
            bin_data["agencies"] = dict(bin_data["agencies"])

        return bins

    def compute_credibility_ranking(self) -> dict:
        """Rank articles and sources by credibility."""
        # Sort results by credibility
        sorted_results = sorted(
            [r for r in self.results if r.get("scores", {}).get("credibility") is not None],
            key=lambda x: x.get("scores", {}).get("credibility", 0.5)
        )

        lowest = sorted_results[:10] if len(sorted_results) >= 10 else sorted_results
        highest = sorted_results[-10:][::-1] if len(sorted_results) >= 10 else sorted_results[::-1]

        return {
            "lowest_credibility": [
                {
                    "title": r.get("article_title", "Unknown")[:80],
                    "agency": r.get("agency"),
                    "author": r.get("author"),
                    "credibility": r.get("scores", {}).get("credibility"),
                    "article_id": r.get("article_id"),
                }
                for r in lowest
            ],
            "highest_credibility": [
                {
                    "title": r.get("article_title", "Unknown")[:80],
                    "agency": r.get("agency"),
                    "author": r.get("author"),
                    "credibility": r.get("scores", {}).get("credibility"),
                    "article_id": r.get("article_id"),
                }
                for r in highest
            ],
        }

    def compute_trend_over_time(self, days: int = 30) -> dict:
        """Compute trends over time (requires date parsing)."""
        daily_stats = defaultdict(lambda: {
            "count": 0,
            "total_bias": 0.0,
            "total_credibility": 0.0,
            "fallacies": 0,
        })

        for result in self.results:
            try:
                date_str = result.get("analyzed_at", "")
                if date_str:
                    date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    day_key = date.strftime("%Y-%m-%d")

                    scores = result.get("scores", {})
                    daily_stats[day_key]["count"] += 1
                    daily_stats[day_key]["total_bias"] += abs(scores.get("bias", 0))
                    daily_stats[day_key]["total_credibility"] += scores.get("credibility", 0.5)
                    daily_stats[day_key]["fallacies"] += scores.get("fallacy_count", 0)
            except (ValueError, TypeError):
                continue

        # Convert to list sorted by date
        trend_data = []
        for day, stats in sorted(daily_stats.items()):
            count = stats["count"]
            if count > 0:
                trend_data.append({
                    "date": day,
                    "articles_analyzed": count,
                    "avg_bias": round(stats["total_bias"] / count, 3),
                    "avg_credibility": round(stats["total_credibility"] / count, 3),
                    "total_fallacies": stats["fallacies"],
                })

        return {"daily_trends": trend_data[-days:]}

    def identify_worst_offenders(self, limit: int = 10) -> dict:
        """Identify articles and authors with most issues."""
        # Articles with most fallacies
        by_fallacies = sorted(
            self.results,
            key=lambda x: x.get("scores", {}).get("fallacy_count", 0),
            reverse=True
        )[:limit]

        # Articles with highest bias
        by_bias = sorted(
            self.results,
            key=lambda x: abs(x.get("scores", {}).get("bias", 0)),
            reverse=True
        )[:limit]

        # Articles with lowest credibility
        by_credibility = sorted(
            [r for r in self.results if r.get("scores", {}).get("credibility") is not None],
            key=lambda x: x.get("scores", {}).get("credibility", 1)
        )[:limit]

        def format_article(r):
            return {
                "title": r.get("article_title", "Unknown")[:80],
                "agency": r.get("agency"),
                "author": r.get("author"),
                "scores": r.get("scores", {}),
                "article_id": r.get("article_id"),
                "fallacy_types": r.get("fallacy_types", []),
            }

        return {
            "most_fallacies": [format_article(r) for r in by_fallacies if r.get("scores", {}).get("fallacy_count", 0) > 0],
            "highest_bias": [format_article(r) for r in by_bias if abs(r.get("scores", {}).get("bias", 0)) > 0.2],
            "lowest_credibility": [format_article(r) for r in by_credibility if r.get("scores", {}).get("credibility", 1) < 0.6],
        }

    def get_summary_stats(self) -> dict:
        """Get overall summary statistics."""
        total = len(self.results)
        if total == 0:
            return {"total_analyzed": 0}

        total_fallacies = sum(r.get("scores", {}).get("fallacy_count", 0) for r in self.results)
        flags_getter = lambda r, key: r.get("flags", {}).get(key) if isinstance(r.get("flags"), dict) else False
        total_with_fallacies = sum(1 for r in self.results if flags_getter(r, "has_fallacies"))
        total_low_cred = sum(1 for r in self.results if flags_getter(r, "low_credibility"))
        total_high_cred = sum(1 for r in self.results if flags_getter(r, "high_credibility"))
        total_sig_bias = sum(1 for r in self.results if flags_getter(r, "has_significant_bias"))

        avg_bias = sum(abs(r.get("scores", {}).get("bias", 0)) for r in self.results) / total
        avg_cred = sum(r.get("scores", {}).get("credibility", 0.5) for r in self.results) / total
        avg_obj = sum(r.get("scores", {}).get("objectivity", 0.5) for r in self.results) / total

        return {
            "total_analyzed": total,
            "total_fallacies_found": total_fallacies,
            "articles_with_fallacies": total_with_fallacies,
            "fallacy_rate_percent": round(total_with_fallacies / total * 100, 1),
            "low_credibility_count": total_low_cred,
            "low_credibility_rate_percent": round(total_low_cred / total * 100, 1),
            "high_credibility_count": total_high_cred,
            "high_credibility_rate_percent": round(total_high_cred / total * 100, 1),
            "significant_bias_count": total_sig_bias,
            "significant_bias_rate_percent": round(total_sig_bias / total * 100, 1),
            "avg_bias_magnitude": round(avg_bias, 3),
            "avg_credibility": round(avg_cred, 3),
            "avg_objectivity": round(avg_obj, 3),
        }

    def generate_full_report(self) -> dict:
        """Generate a comprehensive analytics report."""
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "summary": self.get_summary_stats(),
            "by_agency": self.compute_agency_stats(),
            "by_author": self.compute_author_stats(),
            "fallacy_analysis": self.compute_fallacy_stats(),
            "bias_distribution": self.compute_bias_distribution(),
            "credibility_ranking": self.compute_credibility_ranking(),
            "worst_offenders": self.identify_worst_offenders(),
            "trends": self.compute_trend_over_time(),
        }
