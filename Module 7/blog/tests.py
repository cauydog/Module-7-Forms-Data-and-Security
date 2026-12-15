from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Post,Comment

class BlogWorkflowTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username='student',password='ExamplePassword123!')
        self.post=Post.objects.create(author=self.user,title='Published post',text='Hello world',published_date=timezone.now())

    def test_public_post_list_and_detail(self):
        self.assertContains(self.client.get(reverse('post_list')),'Published post')
        self.assertContains(self.client.get(reverse('post_detail',args=[self.post.pk])),'Hello world')

    def test_anonymous_cannot_write_posts(self):
        self.assertEqual(self.client.get(reverse('post_new')).status_code,302)
        self.assertEqual(self.client.get(reverse('post_draft_list')).status_code,302)

    def test_draft_and_publish(self):
        self.client.force_login(self.user)
        response=self.client.post(reverse('post_new'),{'title':'Draft one','text':'Draft text'})
        self.assertEqual(response.status_code,302)
        draft=Post.objects.get(title='Draft one')
        self.assertIsNone(draft.published_date)
        self.client.post(reverse('post_publish',args=[draft.pk]))
        draft.refresh_from_db()
        self.assertIsNotNone(draft.published_date)

    def test_publish_rejects_get(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('post_publish',args=[self.post.pk])).status_code,405)

    def test_comments_hidden_until_approved(self):
        response=self.client.post(reverse('add_comment_to_post',args=[self.post.pk]),{'author':'Reader','text':'Test comment'})
        self.assertEqual(response.status_code,302)
        comment=Comment.objects.get(author='Reader')
        self.assertFalse(comment.approved_comment)
        self.assertNotContains(self.client.get(reverse('post_detail',args=[self.post.pk])),'Test comment')
        self.client.force_login(self.user)
        self.client.post(reverse('comment_approve',args=[comment.pk]))
        self.client.logout()
        self.assertContains(self.client.get(reverse('post_detail',args=[self.post.pk])),'Test comment')

    def test_delete_post(self):
        self.client.force_login(self.user)
        self.client.post(reverse('post_remove',args=[self.post.pk]))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())
