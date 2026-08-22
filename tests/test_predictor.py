"""Unit tests for AP NEET UG Seat Predictor, Data Loader, and Seat Matrix."""

import unittest
import pandas as pd
from medical_predictor.data_loader import load_merit_dataset, search_candidate
from medical_predictor.seat_matrix import (
    get_seat_matrix_summary,
    get_all_medical_colleges,
    get_all_dental_colleges,
    GOVERNMENT_MEDICAL_COLLEGES,
    PRIVATE_MEDICAL_COLLEGES,
    DEEMED_MEDICAL_COLLEGES,
    DENTAL_COLLEGES,
    TOTAL_MBBS_SEATS,
    TOTAL_AIQ_MBBS_SEATS,
    TOTAL_STATE_MBBS_SEATS
)
from medical_predictor.reservation_rules import (
    RESERVATION_PERCENTAGES,
    calculate_category_seats,
    calculate_college_quotas
)
from medical_predictor.prediction_engine import (
    compute_candidate_standing,
    evaluate_college_probability,
    run_full_prediction
)


class TestAPNEETPredictor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = load_merit_dataset()

    def test_seat_matrix_totals(self):
        """Verify all official NMC seat matrix figures."""
        summary = get_seat_matrix_summary()
        self.assertEqual(summary["total_mbbs_seats"], 7465)
        self.assertEqual(summary["total_aiq_mbbs_seats"], 803)
        self.assertEqual(summary["total_state_mbbs_seats"], 6662)
        self.assertEqual(summary["govt_mbbs_colleges_count"], 19)
        self.assertEqual(summary["govt_mbbs_seats"], 3415)
        self.assertEqual(summary["pvt_mbbs_colleges_count"], 20)
        self.assertEqual(summary["pvt_mbbs_seats"], 3800)
        self.assertEqual(summary["deemed_mbbs_seats"], 250)
        self.assertEqual(summary["total_bds_seats"], 1440)
        self.assertEqual(summary["govt_bds_seats"], 160)
        self.assertEqual(summary["pvt_bds_seats"], 1280)
        self.assertEqual(summary["total_bds_colleges_count"], 16)

    def test_data_loader_integrity(self):
        """Verify loading and cleaning of the 14,310 verified candidates."""
        self.assertIsInstance(self.df, pd.DataFrame)
        self.assertGreaterEqual(len(self.df), 14300)
        self.assertIn("NEET Rank", self.df.columns)
        self.assertIn("NEET Score", self.df.columns)
        self.assertIn("Category", self.df.columns)
        self.assertIn("Area", self.df.columns)
        self.assertIn("State_Merit_Rank", self.df.columns)

        # Verify rank sorting
        self.assertTrue(self.df["NEET Rank"].is_monotonic_increasing)
        self.assertEqual(self.df["State_Merit_Rank"].iloc[0], 1)

    def test_search_candidate(self):
        """Test searching candidate by rank and roll number."""
        res = search_candidate("283", self.df)
        self.assertFalse(res.empty)
        self.assertEqual(res.iloc[0]["NEET Rank"], 283)
        self.assertIn("GORRELA", res.iloc[0]["Name of the Candidate"].upper())

    def test_reservation_rules(self):
        """Verify statutory reservation quotas and categories."""
        self.assertEqual(RESERVATION_PERCENTAGES["OC"], 50.0)
        self.assertEqual(RESERVATION_PERCENTAGES["BC-B"], 10.0)
        self.assertEqual(RESERVATION_PERCENTAGES["SC G-II"], 7.0)
        self.assertEqual(RESERVATION_PERCENTAGES["ST"], 6.0)

        seats = calculate_category_seats(100)
        self.assertEqual(seats["OC"], 50)
        self.assertEqual(seats["BC-B"], 10)
        self.assertEqual(seats["ST"], 6)

    def test_prediction_engine_top_ranker(self):
        """Verify top ranker (Rank 283) secures AMC and all premier Govt colleges."""
        pred = run_full_prediction(
            neet_rank=283,
            neet_score=680,
            category="BC-D",
            area="AU",
            gender="Male",
            ews="No",
            minority="Non-Minority",
            df_merit=self.df
        )
        self.assertEqual(pred["standing"]["state_merit_rank"], 1)
        self.assertEqual(pred["overall_status"], "MBBS GOVT SEAT CONFIRMED")
        self.assertGreaterEqual(pred["confirmed_govt_count"], 18)

    def test_prediction_engine_median_ranker(self):
        """Verify median ranker gets private Cat-A seat."""
        pred = run_full_prediction(
            neet_rank=45000,
            neet_score=520,
            category="BC-B",
            area="AU",
            gender="Female",
            ews="No",
            minority="Non-Minority",
            df_merit=self.df
        )
        self.assertGreaterEqual(pred["confirmed_pvt_a_count"], 10)
        self.assertTrue("MBBS" in pred["overall_status"] or "BDS" in pred["overall_status"])

    def test_prediction_engine_low_ranker(self):
        """Verify low ranker (Rank 250,000 OC) is advised for Management Quota / BDS."""
        pred = run_full_prediction(
            neet_rank=250000,
            neet_score=310,
            category="OC",
            area="AU",
            gender="Male",
            ews="No",
            minority="Non-Minority",
            df_merit=self.df
        )
        self.assertEqual(pred["confirmed_govt_count"], 0)
        self.assertTrue("MANAGEMENT" in pred["overall_status"] or "BDS" in pred["overall_status"])


if __name__ == "__main__":
    unittest.main()
