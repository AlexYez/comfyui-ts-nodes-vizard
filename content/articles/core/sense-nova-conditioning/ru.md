# Условия генерации SenseNova

## Пример подключения и ограничения

Готовит условия SenseNova для изображения, генерации с рассуждением, чередования текста и изображений или самокоррекции. Работает с соответствующим CLIP SenseNova, а не с произвольным текстовым энкодером.

Для image подключите текстовые условия и CLIP; референсы добавляются до этой ноды через HiDream-O1 Reference Images. Полученное conditioning направьте в обычный сэмплер. Простая генерация из текста без рассуждения может обойтись одним CLIP Text Encode.

В interleave и self-correction нужны согласованные positive и negative, по одной записи каждого. Когда image_requested становится true, выполните сэмплирование и передайте полученный LATENT в samples следующего этапа. Передавать samples до запроса изображения нельзя. generated_text содержит только текст текущего вызова: полный результат извлекает SenseNova Interleave Decode. Max_tokens ограничивает текущий вызов, а не гарантирует завершение всего диалога.

## Входы и настройки

Снимок ComfyUI 0.47.0. Условные поля показаны вместе с режимом, в котором они доступны; список установленных моделей зависит от вашей системы.

| Вход | Тип | Обязательный | Значения из схемы |
| --- | --- | --- | --- |
| `conditioning` | `CONDITIONING` | да | соединение / значение без фиксированного default |
| `task` | `COMFY_DYNAMICCOMBO_V3` | да | режимы: image, image thinking, interleave, self-correction |
| `task=interleave → thinking` | `BOOLEAN` | да | по умолчанию: true |
| `task=interleave → samples` | `LATENT` | нет | соединение / значение без фиксированного default |
| `task=self-correction → samples` | `LATENT` | нет | соединение / значение без фиксированного default |
| `max_tokens` | `INT` | да | по умолчанию: 1024; минимум: 1; максимум: 8192 |
| `clip` | `CLIP` | нет | соединение / значение без фиксированного default |
| `negative` | `CONDITIONING` | нет | соединение / значение без фиксированного default |

## Выходы

| Выход | Тип | Список |
| --- | --- | --- |
| `conditioning` | `CONDITIONING` | нет |
| `generated_text` | `STRING` | нет |
| `negative` | `CONDITIONING` | нет |
| `image_requested` | `BOOLEAN` | нет |

## Границы проверки

[Закреплённая реализация](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy_extras/nodes_sensenova.py#L44-L200). Схема сверена с чистым CPU-инвентарём. Генерация с весами не выполнялась; человеческое утверждение ожидается.
