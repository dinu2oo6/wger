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

# Django
from django.contrib.auth.models import User
from django.urls import reverse

# wger
from wger.core.tests.base_testcase import WgerTestCase
from wger.measurements.models import Measurement


class CalculatorWeightEntriesTestCase(WgerTestCase):
    """
    Calculating the BMR must not add a weight entry on every click
    """

    def test_repeated_calculations_add_one_entry(self):
        self.user_login('test')
        user = User.objects.get(username='test')
        url = reverse('nutrition:calories:bmr')
        data = {'age': 30, 'height': 180, 'gender': '1', 'weight': 98.76}

        before = Measurement.body_weight_for(user).count()
        for _ in range(3):
            response = self.client.post(url, data)
            self.assertEqual(response.status_code, 200)

        self.assertEqual(Measurement.body_weight_for(user).count(), before + 1)

        # A different weight is recorded again
        data['weight'] = 97.5
        self.client.post(url, data)
        self.assertEqual(Measurement.body_weight_for(user).count(), before + 2)


class CalculatorActivitiesHoursTestCase(WgerTestCase):
    """
    The activity factor is averaged over 24 hours, so the hours have to fill the day
    """

    def post(self, sleep, work, freetime):
        self.user_login('test')
        return self.client.post(
            reverse('nutrition:calories:activities'),
            {
                'sleep_hours': sleep,
                'work_hours': work,
                'work_intensity': '1',
                'sport_hours': 3,
                'sport_intensity': '2',
                'freetime_hours': freetime,
                'freetime_intensity': '1',
            },
        )

    def test_too_few_hours_are_rejected(self):
        response = self.post(4, 1, 1)
        self.assertIn('currently 6', response.content.decode())
        self.assertNotIn('factor', response.content.decode())

    def test_too_many_hours_are_rejected_once(self):
        content = self.post(10, 15, 15).content.decode()
        self.assertIn('currently 40', content)
        self.assertEqual(content.count('currently 40'), 1)

    def test_a_full_day_is_calculated(self):
        content = self.post(8, 8, 8).content.decode()
        self.assertIn('"factor": "1.36"', content)
