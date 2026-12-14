from django.apps import AppConfig
from django.db.models.signals import post_save


def index_loaded_object(sender, instance, raw=False, **kwargs):
    """
    fixture(loaddata)로 넣은 객체도 검색 색인에 올린다.

    Wagtail 2.16은 loaddata로 넣은 데이터도 색인했지만, 새 검색 라이브러리(modelsearch)는
    raw 저장을 건너뛴다(modelsearch/signal_handlers.py). 그러면 예제 데이터로 시작한
    사이트에서 검색 결과가 비므로, 2.16과 같게 raw 저장도 색인한다.
    """
    if not raw:
        return

    from modelsearch import index

    try:
        instance = sender._default_manager.get(pk=instance.pk)
    except sender.DoesNotExist:
        return
    index.insert_or_update_object(instance)


class SearchConfig(AppConfig):
    name = 'bakerydemo.search'

    def ready(self):
        from modelsearch import index

        for model in index.get_indexed_models():
            if getattr(model, 'search_auto_update', True):
                post_save.connect(
                    index_loaded_object,
                    sender=model,
                    dispatch_uid='bakerydemo_index_loaded_%s' % model._meta.label_lower,
                )
