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

# wger
from wger.core.tests.base_testcase import WgerTestCase
from wger.exercises.models import (
    Exercise,
    ExerciseVideo,
)


MP4 = b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom' + b'\x00' * 5000


class VideoSizeTestCase(WgerTestCase):
    """
    The size of a video is stored even if the upload is small or ffmpeg is missing
    """

    def test_size_of_a_small_upload(self):
        video = ExerciseVideo(
            exercise=Exercise.objects.first(),
            video=SimpleUploadedFile('small.mp4', MP4, content_type='video/mp4'),
            license_id=2,
        )
        video.save()

        self.assertEqual(video.size, len(MP4))
        video.refresh_from_db()
        self.assertEqual(video.size, len(MP4))
