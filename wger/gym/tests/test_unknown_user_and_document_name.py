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
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

# wger
from wger.core.tests.base_testcase import WgerTestCase
from wger.gym.models import UserDocument


class UnknownUserTestCase(WgerTestCase):
    """
    Pages for a user that doesn't exist answer with a 404, not with a server error
    """

    def setUp(self):
        super().setUp()
        self.user_login('trainer1')

    def test_unknown_user(self):
        for name in (
            'gym:document:list',
            'gym:document:add',
            'gym:admin_note:list',
            'gym:admin_note:add',
        ):
            response = self.client.get(reverse(name, kwargs={'user_pk': 99999}))
            self.assertEqual(response.status_code, 404, name)

    def test_existing_user_still_works(self):
        response = self.client.get(reverse('gym:document:list', kwargs={'user_pk': 14}))
        self.assertEqual(response.status_code, 200)


class ReplaceDocumentTestCase(WgerTestCase):
    """
    The original name has to follow the file when it is replaced
    """

    def test_original_name_follows_the_new_file(self):
        self.user_login('trainer1')
        document = UserDocument.objects.filter(member_id=14).first()
        self.assertNotEqual(document.original_name, 'second.pdf')

        response = self.client.post(
            reverse('gym:document:edit', kwargs={'pk': document.pk}),
            {
                'name': document.name,
                'note': '',
                'document': SimpleUploadedFile('second.pdf', b'%PDF-1.4 second'),
            },
        )
        self.assertEqual(response.status_code, 302)

        document.refresh_from_db()
        self.assertEqual(document.original_name, 'second.pdf')

    def test_original_name_is_kept_without_a_new_file(self):
        self.user_login('trainer1')
        document = UserDocument.objects.filter(member_id=14).first()
        original = document.original_name

        self.client.post(
            reverse('gym:document:edit', kwargs={'pk': document.pk}),
            {'name': 'Renamed', 'note': 'x'},
        )

        document.refresh_from_db()
        self.assertEqual(document.name, 'Renamed')
        self.assertEqual(document.original_name, original)
