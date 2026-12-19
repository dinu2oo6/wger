# This file is part of wger Workout Manager.
#
# wger Workout Manager is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# wger Workout Manager is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License

# Standard Library
import datetime
from decimal import Decimal

# Django
from django.contrib.auth.models import User
from django.utils import timezone

# wger
from wger.core.tests.base_testcase import WgerTestCase
from wger.exercises.models import Exercise
from wger.manager.models import (
    WorkoutLog,
    WorkoutSession,
)
from wger.trophies.models import UserStatistics
from wger.trophies.services import UserStatisticsService


class IncrementalStatisticsTestCase(WgerTestCase):
    """
    The incremental updates (done by signals) must agree with a full recalculation
    """

    def setUp(self):
        super().setUp()
        self.user = User.objects.get(username='test')
        profile = self.user.userprofile
        profile.time_zone = 'UTC'
        profile.save()

        WorkoutSession.objects.filter(user=self.user).delete()
        WorkoutLog.objects.filter(user=self.user).delete()
        UserStatistics.objects.filter(user=self.user).delete()

    def stats(self) -> UserStatistics:
        return UserStatistics.objects.get(user=self.user)

    def add_session(self, days_ago: int) -> WorkoutSession:
        start = timezone.now().replace(hour=12, minute=0, second=0, microsecond=0)
        start -= datetime.timedelta(days=days_ago)
        return WorkoutSession.objects.create(
            user=self.user,
            datetime_start=start,
            datetime_end=start + datetime.timedelta(hours=1),
        )

    def test_logging_a_missed_day_afterwards_repairs_the_streak(self):
        # trained two days ago and today, yesterday is logged afterwards
        for days_ago in (2, 0, 1):
            self.add_session(days_ago)

        incremental = self.stats()
        self.assertEqual(incremental.current_streak, 3)
        self.assertEqual(incremental.longest_streak, 3)

        full = UserStatisticsService.update_statistics(self.user)
        self.assertEqual(full.current_streak, incremental.current_streak)
        self.assertEqual(full.longest_streak, incremental.longest_streak)

    def test_logging_in_order_still_extends_the_streak(self):
        for days_ago in (2, 1, 0):
            self.add_session(days_ago)

        self.assertEqual(self.stats().current_streak, 3)

    def test_sets_without_repetitions_do_not_count_as_volume(self):
        session = self.add_session(0)
        exercise = Exercise.objects.first()

        WorkoutLog.objects.create(
            user=self.user,
            exercise=exercise,
            session=session,
            weight=Decimal(50),
            repetitions=None,
            repetitions_unit_id=1,
            weight_unit_id=1,
        )
        WorkoutLog.objects.create(
            user=self.user,
            exercise=exercise,
            session=session,
            weight=Decimal(50),
            repetitions=Decimal(10),
            repetitions_unit_id=1,
            weight_unit_id=1,
        )

        incremental = self.stats().total_weight_lifted
        self.assertEqual(incremental, Decimal(500))
        self.assertEqual(
            UserStatisticsService.update_statistics(self.user).total_weight_lifted, incremental
        )
