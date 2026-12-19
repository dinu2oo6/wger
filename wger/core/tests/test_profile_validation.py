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
from unittest.mock import patch

# Django
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.urls import reverse

# wger
from wger.core.models.profile import (
    birthdate_validator,
    validate_daily_hours,
)
from wger.core.tests.base_testcase import WgerTestCase


class BirthdateValidatorTestCase(WgerTestCase):
    """
    The validator must give a validation error or accept, but never crash
    """

    def test_leap_day_birthdates_do_not_crash(self):
        # 2000, 2004 and 1996 are leap years whose +10 / +100 years are not
        for birthdate in (
            datetime.date(2000, 2, 29),
            datetime.date(2004, 2, 29),
            datetime.date(1996, 2, 29),
        ):
            with patch('wger.core.models.profile.datetime') as mock_datetime:
                mock_datetime.date.today.return_value = datetime.date(2026, 12, 19)
                try:
                    birthdate_validator(birthdate)
                except ValidationError:
                    pass  # a validation error is fine, a ValueError is not

    def test_valid_leap_day_birthdate_is_accepted(self):
        with patch('wger.core.models.profile.datetime') as mock_datetime:
            mock_datetime.date.today.return_value = datetime.date(2026, 12, 19)
            birthdate_validator(datetime.date(2000, 2, 29))

    def test_too_young_and_too_old_are_rejected(self):
        with patch('wger.core.models.profile.datetime') as mock_datetime:
            mock_datetime.date.today.return_value = datetime.date(2026, 12, 19)
            with self.assertRaises(ValidationError):
                birthdate_validator(datetime.date(2020, 1, 1))
            with self.assertRaises(ValidationError):
                birthdate_validator(datetime.date(1900, 1, 1))
            with self.assertRaises(ValidationError):
                birthdate_validator(datetime.date(2090, 1, 1))


class DailyHoursTestCase(WgerTestCase):
    def test_sum_has_to_be_24(self):
        validate_daily_hours(8, 8, 8, exact=True)
        validate_daily_hours(7, 8, 8)  # fewer than 24 is fine unless exact is requested
        validate_daily_hours(None, 8, 8, exact=True)  # incomplete data is not checked
        for hours in ((4, 1, 1), (7, 8, 8)):
            with self.assertRaises(ValidationError):
                validate_daily_hours(*hours, exact=True)
        with self.assertRaises(ValidationError):
            validate_daily_hours(10, 15, 15)


class UserProfileApiValidationTestCase(WgerTestCase):
    def setUp(self):
        super().setUp()
        self.user_login('test')
        self.url = reverse('userprofile')

    def patch(self, data):
        return self.client.patch(self.url, data=data, content_type='application/json')

    def test_leap_day_birthdate(self):
        response = self.patch({'birthdate': '2000-02-29'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['birthdate'], '2000-02-29')

    def test_hours_cannot_exceed_24(self):
        self.assertEqual(
            self.patch({'sleep_hours': 10, 'work_hours': 15, 'freetime_hours': 15}).status_code,
            400,
        )
        self.assertEqual(
            self.patch({'sleep_hours': 8, 'work_hours': 8, 'freetime_hours': 8}).status_code,
            200,
        )

    def test_partial_hours_update_uses_stored_values(self):
        self.patch({'sleep_hours': 8, 'work_hours': 8, 'freetime_hours': 8})
        # 9 + 8 + 8 = 25
        self.assertEqual(self.patch({'sleep_hours': 9}).status_code, 400)
        # unrelated fields are not affected
        self.assertEqual(self.patch({'calories': 2600}).status_code, 200)

    def test_age_follows_the_birthdate(self):
        self.patch({'age': 25})
        response = self.patch({'birthdate': '1960-01-01'})
        self.assertEqual(response.status_code, 200)
        expected = (
            datetime.date.today().year
            - 1960
            - ((datetime.date.today().month, datetime.date.today().day) < (1, 1))
        )
        self.assertEqual(User.objects.get(username='test').userprofile.age, expected)
