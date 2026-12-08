"""Reproducible, source-pinned December update; never claims model execution."""
import copy
import hashlib
import subprocess
import catalog as c
import build_september_articles as t
import import_custom_pack_articles as p
from update_november_catalog import prepend_update

DATE = '2026-12-08'
COMMIT = '4ff9e8438fef74e5953a852e9ce22b738f0c837a'
CORE = {
 'SplitImageChannels': ('Разделение каналов изображения', '''Разделяет изображение на красный, зелёный и синий каналы и маску прозрачности. Каждый цветовой выход — трёхканальное серое IMAGE: яркость во всех трёх каналах равна значению выбранного исходного канала.

Подключите Load Image к image, затем сравните red, green и blue через Preview Image. Это помогает выбрать канал для дальнейшей обработки контраста или построения маски. Цветной красный слой здесь не создаётся: выход red показывает интенсивность красного серым.

Выход alpha следует соглашению масок ComfyUI: это 1 − alpha исходника. Для RGB без прозрачности возвращается нулевая маска. Одноканальный вход предварительно расширяется до RGB. Не инвертируйте маску повторно без проверки следующей ноды.'''),
 'ModelMergeMiniMaxH3': ('Смешивание моделей MiniMax H3 по блокам', '''Смешивает две совместимые модели MiniMax H3, задавая долю model1 отдельно для проекций, двух блоков token_refiner, 50 основных блоков и выходных слоёв. Буферы сохраняются от model1.

Подключите две совместимые MODEL и начните с коэффициентов 1,0: это исходная ветка model1. Значение 0,0 выбирает вклад model2 для соответствующего блока; промежуточные значения смешивают веса. Меняйте одну группу за раз и сравнивайте результат при одинаковых настройках генерации.

Это смешивание весов, а не плавное смешивание готовых кадров и не загрузчик LoRA. Совпадение названия семейства не гарантирует совместимость формы весов. Сначала сохраните исходный workflow и проверьте небольшой пример; качество смеси не гарантируется.'''),
 'VideoDeflicker': ('Подавление мерцания с оптическим потоком', '''Уменьшает межкадровые различия после покадровой обработки видео. Сопоставляет движение через RAFT и корректирует кадры с сохранением привязки к их собственным деталям. Требует подключённую модель OPTICAL_FLOW.

Подайте обработанные кадры в images, а устойчивый исходный ролик с тем же порядком кадров — в guide. Разрешение guide может отличаться. Без guide поток оценивается по самим обрабатываемым кадрам, что может слабее подавлять мерцание. Начните со strength 1,0 и threshold 0,1 на одном плане.

Большая strength сильнее сглаживает различия, но может смягчать мелкие детали. При strength 0 кадры проходят без обработки. Bidirectional усредняет прямой и обратный проходы: это уменьшает отставание за движением ценой двух проходов. Threshold защищает крупные изменения от сглаживания; при нуле эта защита отключена. Не смешивайте монтажные склейки в одном тестовом фрагменте. Нода требует вычислений модели и не равна лёгкой коррекции общей яркости TS Deflicker.'''),
 'SenseNovaConditioning': ('Условия генерации SenseNova', '''Готовит условия SenseNova для изображения, генерации с рассуждением, чередования текста и изображений или самокоррекции. Работает с соответствующим CLIP SenseNova, а не с произвольным текстовым энкодером.

Для image подключите текстовые условия и CLIP; референсы добавляются до этой ноды через HiDream-O1 Reference Images. Полученное conditioning направьте в обычный сэмплер. Простая генерация из текста без рассуждения может обойтись одним CLIP Text Encode.

В interleave и self-correction нужны согласованные positive и negative, по одной записи каждого. Когда image_requested становится true, выполните сэмплирование и передайте полученный LATENT в samples следующего этапа. Передавать samples до запроса изображения нельзя. generated_text содержит только текст текущего вызова: полный результат извлекает SenseNova Interleave Decode. Max_tokens ограничивает текущий вызов, а не гарантирует завершение всего диалога.'''),
 'SenseNovaInterleaveDecode': ('Извлечение результата SenseNova Interleave', '''Извлекает текст, изображения и рассуждение из истории, созданной SenseNova Conditioning в режиме interleave или self-correction. Это разбор накопленного результата, а не обычный VAE Decode для произвольного латента.

Подключите тот же CLIP и итоговое conditioning. Если последний этап запросил картинку, подайте LATENT последнего KSampler в samples, иначе декодирование остановится с просьбой подключить его. В цикле используйте End Loop с отключённым accumulate.

Выход images — список сгенерированных изображений; входные референсы исключаются. Если картинки не были сгенерированы, потребители этого выхода пропускаются через ExecutionBlocker. Text и thinking возвращаются отдельно. Случайные условия от другой модели или обычный CLIP Text Encode без истории interleave здесь не подходят.'''),
}

def main():
    cap = c.ROOT / '.upstream-cache/dec08-inventory/comfyui-inventory-v0.47.0'
    for name in ('object-info.json', 'system-stats.json', 'node-replacements.json'):
        (c.CONTENT / ('runtime/comfyui-0.47.0.' + name)).write_bytes((cap / name).read_bytes())
    inv = c.object_info_nodes(c.load_json(cap / 'object-info.json'))
    old = c.object_info_nodes(c.load_json(c.CONTENT / 'runtime/comfyui-0.45.0.object-info.json'))
    existing = {m['runtimeIdentity']['classType']: (path, m) for path in (c.CONTENT/'articles/core').glob('*/manifest.json') if (m := c.load_json(path))}
    t.SOURCE_ROOT, t.COMMIT = c.ROOT / '.comfyui-source-0.47.0', COMMIT
    assert set(CORE) == c.local_generation_nodes(inv).keys() - c.local_generation_nodes(old).keys()
    added = []
    for key, (title, prose) in CORE.items():
        m = copy.deepcopy(existing['TextGenerateV2'][1])
        aid = 'core.' + t.slug(key)
        path = c.CONTENT / 'articles/core' / t.slug(key) / 'manifest.json'
        loc, _ = t.source_location(key, inv[key])
        m.update(articleId=aid, title=title, summary=prose.split('\n\n')[0], status='draft', experimental=bool(inv[key].get('experimental')), searchAliases=[key,title], tags=[key,inv[key]['category']], concepts=[title], assets=[])
        m['runtimeIdentity'].update(classType=key, pythonModule=inv[key]['python_module'], aliases=[])
        m['relations'] = {'related': [], 'alternatives': [], 'replacedBy': None}
        m['editorial'].update(state='in_review', schemaHash=c.schema_fingerprint(key, inv[key]), reviewedAt=DATE, factsReviewedAt=DATE, reviewedBy='Pinned implementation review; human approval pending')
        m['compatibility'].update(comfyui='>=0.47.0', frontend='>=1.59.15', verifiedOn=DATE, sourceRevision=f'ComfyUI 0.47.0 @ {COMMIT}')
        m['sources'] = [{'sourceId':aid+'-source','title':key+' implementation','url':loc['url'],'publisher':'Comfy-Org','kind':'source','accessedAt':DATE,'supports':['назначение','параметры','ограничения']}]
        c.write_json(path,m)
        (path.parent/'ru.md').write_text(f'# {title}\n\n## Пример подключения и ограничения\n\n{prose}\n\n'+t.schema_table(inv[key]).replace('Снимок ComfyUI 0.37.0','Снимок ComfyUI 0.47.0')+f'\n\n## Границы проверки\n\n[Закреплённая реализация]({loc["url"]}). Схема сверена с чистым CPU-инвентарём. Генерация с весами не выполнялась; человеческое утверждение ожидается.\n',encoding='utf-8')
        ledger = copy.deepcopy(c.load_json(c.CONTENT/'research/reviews/core.text-encode-fibo2.json'))
        ledger.update(articleId=aid,updatedAt=DATE)
        ledger['node'].update(classType=key,pythonModule=inv[key]['python_module'])
        ledger['baseline'].update(comfyui='0.47.0',frontend='1.59.15',sourceCommit=COMMIT,workflowTemplatesJson='not executed in this update',embeddedDocs='implementation primary')
        ledger['evidence'].update(runtimeInventory='runtime/comfyui-0.47.0.object-info.json',sourceLocations=[loc],workflows=[])
        ledger['checks'].update(implementationRead=True,runtimeCompared=True,officialCasesInspected=False,exampleSchemaValidated=False,exampleExecuted=False,russianEdited=True,factsRecheckedAfterEditing=True)
        ledger['knownGaps']=['Human approval pending; no model execution or official workflow qualification in this update']
        c.write_json(c.CONTENT/'research/reviews'/f'{aid}.json',ledger)
        added.append(aid)
    notes = {'CreateCameraInfo':'Добавлены camera_type (perspective/orthographic) и необязательный mesh. При подключённом mesh координаты считаются от центра его bounding box в единицах диаметра bounding sphere. Одинаковые настройки можно применять к разным mesh. Zoom меняет фокусное увеличение без перемещения камеры.', 'TextGenerateV2':'Добавлен system_prompt: заменяет системную инструкцию шаблона модели, но игнорируется без use_default_template. MTP теперь выбирается из auto/off, фиксированной глубины и tree-режимов. Без MTP-весов эффекта нет; одинаковый seed не гарантирует совпадения с результатом без MTP.'}
    for key,note in notes.items():
        path,m=existing[key]
        loc,_=t.source_location(key,inv[key])
        body=path.parent/'ru.md'
        body.write_text(prepend_update(body.read_text(encoding='utf-8'),'dec08',f'**ComfyUI 0.47.0.** {note}\n\n[Реализация]({loc["url"]}). Ниже сохранено описание предыдущей версии; полная повторная проверка не заявляется.'),encoding='utf-8')
    repo=c.ROOT/'.upstream-cache/timesaver-dec08'
    sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()
    nodes=p.timesaver_nodes(repo)
    prior=c.load_json(c.CONTENT/'inventory/custom/comfyui-timesaver.json')
    new=[n for n in nodes if n['classType'] in {'TS_AudioSaver','TS_YuE2CheckpointLoader','TS_YuE2CoverScore','TS_Deflicker','TS_LTX_ReferenceConditioning','TS_VideoSeamRepair'}]
    p.ACCESSED=DATE
    pack={'slug':'comfyui-timesaver','repo':'AlexYez/comfyui-timesaver','commit':sha,'version':'12.13.25'}
    for n in new:
        assert n['documentationPath'], n
        m,body,review=p.article_and_review(pack,n,repo)
        body+='\n\n## Границы проверки\n\nОписание взято из русской справки автора текущего пака и сопоставлено с регистрацией. Проверка генерации с моделями и человеческое утверждение не выполнены.\n'
        path=c.CONTENT/'articles/custom/comfyui-timesaver'/p.slugify(n['classType'])/'manifest.json'
        c.write_json(path,m)
        (path.parent/'ru.md').write_text(body,encoding='utf-8')
        c.write_json(c.CONTENT/'research/reviews'/f'{m["articleId"]}.json',review)
        added.append(m['articleId'])
    c.write_json(c.CONTENT/'inventory/custom/comfyui-timesaver.json',{**prior,'sourceCommit':sha,'version':'12.13.25','capturedAt':DATE,'nodes':nodes})
    for n in nodes:
        path=c.CONTENT/'articles/custom/comfyui-timesaver'/p.slugify(n['classType'])/'manifest.json'
        m=c.load_json(path)
        if n not in new:
            m['compatibility']['sourceRevision'] += (f'; registration checked at {sha}' if sha not in m['compatibility']['sourceRevision'] else '')
            sid=m['articleId']+'-dec08-registration'
            m['sources']=[s for s in m['sources'] if s['sourceId']!=sid]+[{'sourceId':sid,'title':'TimeSaver 12.13.25 registration (not full article re-review)','url':f'https://github.com/AlexYez/comfyui-timesaver/blob/{sha}/{n["sourcePath"]}','publisher':'AlexYez','kind':'source','accessedAt':DATE,'supports':['runtime registration only']}]
            c.write_json(path,m)
    pack_notes={'TS_AudioLoader':'Полноэкранный редактор открывается кнопкой над волной. Вписать сохраняет выделение, а Сбросить обрезку выбирает весь файл. Вход path от Batch Source главнее выбранного файла: обрезка интерфейса к нему не применяется. Для расчёта числа кадров используйте duration_seconds; duration округляется вверх.', 'TS_AngleSelect':'Добавлен пресет Qwen Image 2.1 QMA с триггером <qma>. Он требует соответствующую QMA LoRA и исходное изображение в edit-workflow. Направление задаётся относительно камеры исходника. Не заменяйте токены пресета обычной литературной фразой: нода выдаёт формулировки, используемые при обучении выбранной LoRA.'}
    for key,note in pack_notes.items():
        note=note.replace('<qma>', '`<qma>`')
        body=c.CONTENT/'articles/custom/comfyui-timesaver'/p.slugify(key)/'ru.md'
        body.write_text(prepend_update(body.read_text(encoding='utf-8'),'dec08',f'**TimeSaver 12.13.25.** {note}\n\n[Текущая справка автора](https://github.com/AlexYez/comfyui-timesaver/blob/{sha}/js/docs/{key}/ru.md).'),encoding='utf-8')
    artius=c.ROOT/'.upstream-cache/artius-dec08'
    artius_sha=subprocess.check_output(['git','-C',str(artius),'rev-parse','HEAD']).decode().strip()
    body=c.CONTENT/'articles/custom/comfyui-artius-browser/artius-browser/ru.md'
    body.write_text(prepend_update(body.read_text(encoding='utf-8'),'dec08',f'**Artius Browser 1.20.17.** Расширение остаётся медиатекой в боковой панели: get_node_list() возвращает пустой список. Assets и Workflows имеют независимые настройки поиска и просмотра. Автоиндексация использует имена результатов генерации; резервное полное сканирование ждёт свободной очереди. Внешний FFmpeg/ffprobe нужен для части аудио- и видеопревью, но не обязателен для запуска ComfyUI. Экспорт промптов и копирование путей в руководстве отмечены как local draft — не считайте их гарантированными функциями установленного релиза.\n\n[README](https://github.com/AlexYez/comfyui-artius-browser/blob/{artius_sha}/README.md) · [Руководство](https://github.com/AlexYez/comfyui-artius-browser/blob/{artius_sha}/guides/ru.md). Ниже сохранена историческая статья.'),encoding='utf-8')
    manifest=c.load_json(c.CATALOG_MANIFEST)
    manifest.update(catalogVersion='0.3.5',generatedAt=DATE+'T00:00:00Z')
    manifest['articles']=sorted(x.relative_to(c.CONTENT).as_posix() for x in (c.CONTENT/'articles').glob('**/manifest.json'))
    c.write_json(c.CATALOG_MANIFEST,manifest)
    update=c.load_json(c.CONTENT/'update-manifest.json')
    update.update(catalogVersion='0.3.5',publishedAt=DATE+'T00:00:00Z',signature=None)
    update['inventory'].update(source='runtime/comfyui-0.47.0.object-info.json',comfyuiVersion='0.47.0',frontendVersion='1.59.15',capturedAt=DATE+'T00:00:00Z')
    update['changes']['added']=sorted(set(update['changes']['added'])|set(added))
    update['changes']['summary']='ComfyUI 0.47.0: пять новых локальных нод; шесть новых нод TimeSaver 12.13.25. Компактная кнопка справочника. Alpha, человеческое утверждение ожидается.'
    c.write_json(c.CONTENT/'update-manifest.json',update)
    report=c.inventory_report(c.CONTENT/'runtime/comfyui-0.47.0.object-info.json',c.CONTENT/'runtime/comfyui-0.47.0.node-replacements.json',c.CONTENT/'runtime/comfyui-0.47.0.system-stats.json',c.CONTENT/'runtime/comfyui-0.45.0.object-info.json')
    report['inventory']['path']='content/runtime/comfyui-0.47.0.object-info.json'
    report['baseline']['path']='content/runtime/comfyui-0.45.0.object-info.json'
    c.write_json(c.CONTENT/'runtime/comfyui-0.47.0.inventory-report.json',report)
    c.write_json(c.CONTENT/'research/dec08-2026-update.json',{'checkedThrough':DATE,'comfyui':'0.47.0','frontend':'1.59.15','sourceCommit':COMMIT,'artifactRun':48068009283,'timesaverCommit':sha,'timesaver':'12.13.25','addedArticles':added,'changedCore':list(notes),'exampleExecuted':False,'humanApproved':False,'scope':'New local server IDs; targeted core changes. Historical articles and nightly not fully requalified. CosyVoice unchanged; Artius remains a concept, not a server node.','captureHashes':{n:hashlib.sha256((cap/n).read_bytes()).hexdigest() for n in ('object-info.json','system-stats.json','node-replacements.json')}})
    print('Added',len(added),'total',len(manifest['articles']))

if __name__ == '__main__':
    main()
