# -*- coding: utf-8 -*-
import unittest

import _helpers  # noqa: F401
import news_filter


class NewsFilterTests(unittest.TestCase):
    def test_keeps_business_and_tech_news(self):
        self.assertGreater(news_filter.score_news("Banklar arasında yeni kredit layihəsi", "news_az"), 0)
        self.assertGreater(news_filter.score_news("Süni intellekt startapı investisiya aldı", "news_az"), 0)

    def test_drops_entertainment_crime_and_weather(self):
        for title in (
            "Futbol klubu yeni oyunçu aldı",
            "Müğənni toyunda şou etdi",
            "Bakıda qəza baş verdi",
            "Sabah yağış yağacaq — hava proqnozu",
        ):
            self.assertEqual(news_filter.score_news(title, "news_az"), 0, title)

    def test_tech_filter(self):
        self.assertGreater(news_filter.score_news("OpenAI releases new model for developers", "news_tech"), 0)
        self.assertEqual(news_filter.score_news("Best Black Friday deal on shoes", "news_tech"), 0)

    def test_filter_caps_per_source_and_sorts_by_date(self):
        rows = []
        for i in range(5):
            rows.append(
                {
                    "title": "Bank sektoru üzrə yeni layihə %d" % i,
                    "source": "Report.az",
                    "published_ts": 100 + i,
                }
            )
        rows.append(
            {
                "title": "Texnologiya şirkəti yeni ofis açdı",
                "source": "APA",
                "published_ts": 999,
            }
        )
        rows.append({"title": "Futbol xəbəri", "source": "APA", "published_ts": 1000})
        out = news_filter.filter_news(rows, "news_az", per_source=2, limit=10)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["source"], "APA")
        self.assertEqual(out[0]["published_ts"], 999)
        self.assertEqual(sum(1 for r in out if r["source"] == "Report.az"), 2)
        self.assertTrue(all(r["score"] > 0 for r in out))


if __name__ == "__main__":
    unittest.main()
