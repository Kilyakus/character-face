# character-face

Самостоятельный ESM-плагин. Хост передаёт Three.js и FBXLoader одной версии. При импорте нет сетевых запросов и создания сцены.

```js
import * as THREE from 'three';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import { createFace } from 'character-face';
const plugin = createFace({THREE, FBXLoader});
const result = await plugin.build({baseURL: new URL('/assets/head/', location.origin)});
scene.add(result.group);
// При выгрузке: result.dispose();
```

Раздавайте `reference/models/head/` как `/assets/head/`, сохранив вложенность FBX и Textures. Список ресурсов: `FACE_ASSETS`. По умолчанию FBX масштабируется на 0.01 один раз. `bytes` заменяет загрузку FBX, но не текстур. `signal` прерывает fetch; синхронный parse не прерывается.

`character-face/character` — профиль хоста. Его `model.build` асинхронный, возвращает результат со скелетом (как у Akii); соединение с телом выполняет хост. Для управления ресурсами используйте основной API. `npm test` проверяет контракт без ресурсов. Перед публикацией проверьте `npm pack --dry-run`: в files входят src и reference. Убедитесь, что есть права на распространение исходников.

Это подключение FBX, а не перенос движка Studio, шейдеров, драйверов Blender или физики. Большое количество морфов требует проверки лимитов GPU хоста.
