'use strict';

const TEXT = {
    en: {
        convert_page: 'Convert', live_page: 'Live', release: 'Free memory', add: 'Add', clear: 'Clear',
        gpu_idle: 'Model not loaded', gpu_loaded: 'Model loaded, {size} GB', gpu_offline: 'Not connected',
        download_all: 'Download all (ZIP)', save_folder: 'Save folder', files_count: '{count} files',
        empty_title: 'Drop photos or videos here',
        empty_hint: 'Stereopair works out the depth of each picture and draws a view for each eye.',
        choose_files: 'Choose files', choose_folder: 'Choose folder', fullscreen: 'Full screen',
        view_as: 'View as', settings: 'Settings', output: 'Output', stereo: 'Stereo', scene: '3D scene',
        single: 'Single view', depth: 'Depth', depth_all: 'Use this depth for all files',
        subtle: 'Subtle', natural: 'Natural', deep: 'Deep', extreme: 'Extreme',
        photo_format: 'Photo format', format_jpeg: 'JPEG, smaller', format_png: 'PNG, lossless',
        video: 'Video', quality: 'Quality', q_standard: 'Standard, best', q_mixed: 'Mixed precision (BF16)',
        q_fewer: 'Fewer tiles, may show seams', q_compact: 'Compact, faster', q_draft: 'Draft, fastest',
        fps: 'Frame rate', source_fps: 'Same as source', video_format: 'Format', format_auto: 'Same as source',
        format_mp4: 'MP4, with audio', format_gif: 'GIF, silent',
        fps_hint: 'A lower frame rate finishes sooner. The clip keeps its length.',
        near_limit: 'Close-up limit', near_hint: 'Lower this if close objects split apart. Raise it for a stronger pop-out effect. It only matters when the background is much farther away.',
        reddit: 'Reddit mode', reddit_hint: 'Keeps images under 20 MB and GIFs under 100 MB. MP4 videos have no limit.',
        fitting: 'Fitting Reddit\'s size limit…',
        advanced: 'Advanced', batch: 'Frames per batch', fast_gpu: 'Fast GPU rendering, uses more memory',
        hint_stereo: 'Two views side by side, one for each eye.',
        hint_scene: 'A PLY file for 3D viewers, and a video that moves around the scene.',
        hint_single: 'One video seen from a slightly shifted camera.',
        hint_mixed: 'Photos become 3D scenes. Videos become a single shifted view.',
        convert: 'Convert', convert_again: 'Convert again', convert_many: 'Convert {count} files',
        stop: 'Stop after this file', stop_video: 'Stop and save video', stopping: 'Finishing up…',
        compare: 'Compare depths', compare_close: 'Close comparison',
        download_stereo: 'Download image', download_ply: 'Download PLY', download_orbit: 'Download video',
        download_video: 'Download video', download_gif: 'Download GIF',
        sbs: 'Side by side', layout: 'Viewing', parallel: 'Parallel', cross: 'Cross-eyed',
        layout_parallel: 'Relax your eyes and look through the screen. Also right for headsets.',
        layout_cross: 'Cross your eyes until the two pictures meet. The views are swapped.', wiggle: 'Wiggle', anaglyph: 'Red/cyan', original: 'Original', result: 'Result',
        ready: 'Ready', queued: 'Waiting', working: 'Converting…', done: 'Done', stopped: 'Stopped, partly saved',
        failed: 'Failed', changed: 'Settings changed', remove: 'Remove {name}',
        frames: 'Frame {done} of {total}', frames_open: '{done} frames done',
        batch_fallback: 'Batch size lowered to {size} to save memory.',
        gpu_fallback: 'Switched to slower rendering to save memory.',
        bf16_unavailable: 'BF16 is unavailable on this GPU. Using FP32.',
        no_preview: 'This browser cannot show {name}, but Stereopair can still convert it.',
        ply_only: 'Your 3D scene is ready to download.', skipped: 'Skipped {count} files that are not photos or videos.',
        no_media: 'No photos or videos found.', unreachable: 'Cannot reach Stereopair. Check that it is still running.',
        depth_waiting: 'The new depth will appear when the current conversion allows it.',
        depth_expired: 'Convert this photo again to see the new depth.', preparing: 'Preparing files…',
        downloading: 'Downloading {count} of {total} files. Allow multiple downloads if your browser asks.',
        downloaded: 'Sent {count} of {total} files to your browser\'s downloads.',
        saving: 'Saving files to {folder}…', saved: 'Saved {count} of {total} files to {folder}.',
        summary: '{done} of {total} files converted.', toggle_play: 'Click the picture to play or pause.',
    },
    'zh-CN': {
        convert_page: '转换', live_page: '实时', release: '释放内存', add: '添加', clear: '清空',
        gpu_idle: '模型未加载', gpu_loaded: '模型已加载，{size} GB', gpu_offline: '未连接',
        download_all: '全部下载（ZIP）', save_folder: '保存到文件夹', files_count: '{count} 个文件',
        empty_title: '将照片或视频拖到此处',
        empty_hint: 'Stereopair 会计算每个画面的深度，并为每只眼睛绘制一个视角。',
        choose_files: '选择文件', choose_folder: '选择文件夹', fullscreen: '全屏',
        view_as: '查看方式', settings: '设置', output: '输出', stereo: '立体', scene: '3D 场景',
        single: '单视角', depth: '深度', depth_all: '将此深度用于所有文件',
        subtle: '轻微', natural: '自然', deep: '较深', extreme: '极深',
        photo_format: '照片格式', format_jpeg: 'JPEG，文件较小', format_png: 'PNG，无损',
        video: '视频', quality: '质量', q_standard: '标准，质量最佳', q_mixed: '混合精度（BF16）',
        q_fewer: '减少分块，可能出现接缝', q_compact: '精简，较快', q_draft: '草稿，最快',
        fps: '帧率', source_fps: '与源文件相同', video_format: '格式', format_auto: '与源文件相同',
        format_mp4: 'MP4，含音频', format_gif: 'GIF，无声',
        fps_hint: '帧率越低，完成越快。视频时长保持不变。',
        near_limit: '近景限制', near_hint: '如果近处物体出现重影，请调低；想要更强的出屏效果，请调高。仅在背景远得多时才有作用。',
        reddit: 'Reddit 模式', reddit_hint: '图片小于 20 MB，GIF 小于 100 MB。MP4 视频不受限制。',
        fitting: '正在调整到 Reddit 的大小限制…',
        advanced: '高级', batch: '每批帧数', fast_gpu: '快速 GPU 渲染，占用更多内存',
        hint_stereo: '左右并排的两个视角，每只眼睛各一个。',
        hint_scene: '可用于 3D 查看器的 PLY 文件，以及环绕场景的视频。',
        hint_single: '从略微偏移的相机看到的单个视频。',
        hint_mixed: '照片生成 3D 场景，视频生成单个偏移视角。',
        convert: '转换', convert_again: '重新转换', convert_many: '转换 {count} 个文件',
        stop: '完成此文件后停止', stop_video: '停止并保存视频', stopping: '正在收尾…',
        compare: '比较深度', compare_close: '关闭比较',
        download_stereo: '下载图片', download_ply: '下载 PLY', download_orbit: '下载视频',
        download_video: '下载视频', download_gif: '下载 GIF',
        sbs: '并排', layout: '观看方式', parallel: '平行眼', cross: '交叉眼',
        layout_parallel: '放松双眼，看向屏幕后方。也适用于头显。',
        layout_cross: '将双眼向内交叉，直到两幅画面重合。左右视角已互换。', wiggle: '摆动', anaglyph: '红/青', original: '原图', result: '结果',
        ready: '就绪', queued: '等待中', working: '正在转换…', done: '完成', stopped: '已停止，已保存部分',
        failed: '失败', changed: '设置已更改', remove: '移除 {name}',
        frames: '第 {done} 帧，共 {total} 帧', frames_open: '已完成 {done} 帧',
        batch_fallback: '为节省内存，每批帧数已降至 {size}。',
        gpu_fallback: '为节省内存，已切换到较慢的渲染方式。',
        bf16_unavailable: '此 GPU 不支持 BF16，已使用 FP32。',
        no_preview: '此浏览器无法显示 {name}，但 Stereopair 仍可转换。',
        ply_only: '3D 场景已可下载。', skipped: '已跳过 {count} 个非照片或视频文件。',
        no_media: '未找到照片或视频。', unreachable: '无法连接 Stereopair，请检查它是否仍在运行。',
        depth_waiting: '当前转换允许时将显示新的深度。',
        depth_expired: '请重新转换此照片以查看新的深度。', preparing: '正在准备文件…',
        downloading: '正在下载第 {count} / {total} 个文件。如果浏览器询问，请允许下载多个文件。',
        downloaded: '已将 {count} / {total} 个文件交给浏览器下载。',
        saving: '正在将文件保存到 {folder}…', saved: '已将 {count} / {total} 个文件保存到 {folder}。',
        summary: '已转换 {done} 个文件，共 {total} 个。', toggle_play: '点击画面可播放或暂停。',
    },
};

const $ = id => document.getElementById(id);
const VIDEO = /\.(mp4|mov|m4v|webm|mkv|avi|mpeg|mpg|wmv|ogv|3gp|ts|m2ts|mts)$/i;
const IMAGE = /\.(jpe?g|png|webp|bmp|tiff?|heic|heif|avif)$/i;
const DEPTH_STEPS = [['subtle', 100], ['natural', 200], ['deep', 400], ['extreme', 600]];
const COMPARE_DEPTHS = [50, 100, 200, 300, 400, 600];
const MODES = ['sbs', 'wiggle', 'anaglyph', 'original'];
const SETTINGS = ['imageFormat', 'predictionMode', 'outputFps', 'videoFormat', 'batchSize', 'gpuFastMode', 'nearLimit', 'reddit'];
const WIGGLE_MS = 260;
const VIEW_MAX_WIDTH = 1600;  // Pixels per eye on the preview canvas.

let lang = 'en';
let items = [];
let selected = null;
let folderName = '';
let output = 'stereo';
let mode = 'sbs';
let layout = 'parallel';  // Or 'cross', with the right-eye view on the left.
let defaultDepth = 200;
let running = false;
let stopRequested = false;
let follow = true;  // Show each file as it is converted, until the person picks one.
let comparing = false;
let nextId = 1;
let message = null;

function t(key, values = {}) {
    return (TEXT[lang][key] ?? TEXT.en[key]).replace(/\{(\w+)\}/g, (_, name) => values[name]);
}

function store(name, value) {
    try {
        if (value === undefined) return localStorage.getItem(name);
        localStorage.setItem(name, value);
    } catch { /* Private browsing can refuse storage. */ }
    return null;
}

const readSetting = control => control.type === 'checkbox' ? control.checked : control.value;

function saveSettings() {
    const values = Object.fromEntries(SETTINGS.map(id => [id, readSetting($(id))]));
    store('sharp-settings', JSON.stringify({...values, output}));
}

function loadSettings() {
    let saved;
    try { saved = JSON.parse(store('sharp-settings')); } catch { /* Use the defaults. */ }
    if (!saved || typeof saved !== 'object') return;
    for (const id of SETTINGS) {
        const control = $(id);
        if (control.type === 'checkbox') control.checked = saved[id] ?? control.defaultChecked;
        else if (control.type === 'range') control.value = saved[id] ?? control.defaultValue;
        else if ([...control.options].some(option => option.value === saved[id])) control.value = saved[id];
    }
    if (saved.output === 'scene') output = 'scene';
}

function say(key, values, isError = false) {
    message = key ? {key, values, isError} : null;
    showMessage();
}

function sayError(error) {
    message = {text: error.message, isError: true};
    showMessage();
}

function showMessage() {
    $('statusText').textContent = message ? message.text ?? t(message.key, message.values) : '';
    $('statusText').classList.toggle('error', Boolean(message?.isError));
}

async function request(url, options) {
    let response;
    try {
        response = await fetch(url, options);
    } catch (error) {
        if (error.name === 'AbortError') throw error;
        throw new Error(t('unreachable'));
    }
    if (response.ok) return response;
    const data = await response.json().catch(() => null);
    const failure = new Error(data?.error || `HTTP ${response.status}`);
    failure.status = response.status;
    throw failure;
}

const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

// Files ------------------------------------------------------------------------------------------

function fileKind(file) {
    if (file.type === 'image/gif' || /\.gif$/i.test(file.name)) return 'gif';
    if (file.type.startsWith('video/') || VIDEO.test(file.name)) return 'video';
    if (file.type.startsWith('image/') || IMAGE.test(file.name)) return 'photo';
    return null;
}

const isPhoto = item => item.kind === 'photo';
const hasStereoPhoto = item => Boolean(item?.result?.stereo_url);

// The settings that change how a stereo view is drawn.
const drawKey = item => `${item.depth}/${$('nearLimit').value}`;

// A finished file needs converting again when one of these values changes.
// Photos can change depth and format without another conversion.
function signature(item) {
    if (isPhoto(item)) return output;
    const video = ['predictionMode', 'outputFps', 'videoFormat', 'batchSize', 'gpuFastMode'];
    return JSON.stringify([output, output === 'stereo' ? drawKey(item) : 0, ...video.map(id => readSetting($(id)))]);
}

const isBusy = item => item.state === 'working' || item.state === 'queued';
const needsConversion = item => !isBusy(item) && item.made !== signature(item);

function addFiles(list, folder = '') {
    const files = [...list].filter(file => !file.name.startsWith('.'));
    const added = files.filter(fileKind).map(file => ({
        id: nextId++, file, kind: fileKind(file), url: URL.createObjectURL(file), depth: defaultDepth,
        state: 'ready', progress: null, result: null, made: null, saved: null, videos: null, fits: {}, error: '',
        viewUrl: null, row: null,
    }));
    if (!added.length) {
        if (files.length) say('no_media', {}, true);
        return;
    }
    if (!items.length) folderName = folder;
    items.push(...added);
    const skipped = files.length - added.length;
    say(skipped ? 'skipped' : null, {count: skipped});
    select(added[0]);
}

function removeItem(item) {
    if (item.state === 'working') return;
    const index = items.indexOf(item);
    items.splice(index, 1);
    item.row?.remove();
    URL.revokeObjectURL(item.url);
    if (item.viewUrl) URL.revokeObjectURL(item.viewUrl);
    if (selected === item) select(items[Math.min(index, items.length - 1)] ?? null);
    else render();
}

async function droppedFiles(transfer) {
    // Entries must be read before the event ends. Folders can then load in the background.
    const entries = [...transfer.items].map(item => item.webkitGetAsEntry?.()).filter(Boolean);
    if (!entries.some(entry => entry.isDirectory)) return {files: [...transfer.files], folder: ''};
    const files = [];
    async function visit(entry) {
        if (entry.isFile) {
            files.push(await new Promise((resolve, reject) => entry.file(resolve, reject)));
            return;
        }
        const reader = entry.createReader();
        for (;;) {
            const children = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
            if (!children.length) return;
            for (const child of children) await visit(child);
        }
    }
    for (const entry of entries) await visit(entry);
    return {files, folder: entries.length === 1 ? entries[0].name : ''};
}

function select(item) {
    selected = item;
    comparing = false;
    showStage();
    render();
    // Another file's "use for all" can change the depth of a finished photo.
    if (hasStereoPhoto(item) && item.made && item.shownKey !== drawKey(item)) refreshDepth(item);
    item?.row?.scrollIntoView({block: 'nearest'});
}

// Conversion --------------------------------------------------------------------------------------

async function convertItem(item) {
    const made = signature(item);
    const depth = item.depth;
    const key = drawKey(item);
    const format = $('imageFormat').value;
    const madeLayout = layout;
    const stereoVideo = output === 'stereo' && !isPhoto(item);
    const form = new FormData();
    form.append('file', item.file);
    form.append('output_mode', output);
    if (output === 'stereo') {
        form.append('depth_strength', String(depth / 100));
        form.append('near_limit', $('nearLimit').value);
        form.append('view_layout', layout);
    }
    if (isPhoto(item)) {
        form.append('image_format', format);
    } else {
        form.append('output_fps', $('outputFps').value);
        form.append('output_format', $('videoFormat').value);
        form.append('batch_size', $('batchSize').value);
        form.append('prediction_mode', $('predictionMode').value);
        form.append('gpu_fast_mode', String($('gpuFastMode').checked));
    }
    item.state = 'working';
    item.progress = null;
    item.error = '';
    if (follow && selected !== item) select(item);
    render();
    try {
        const response = await request('/api/predict', {method: 'POST', body: form});
        let data = await response.json();
        if (data.status_url) data = await followVideo(item, data.status_url);
        const fits = {};
        if ($('reddit').checked) {
            item.progress = null;
            item.fitting = true;
            render();
            // A failure here must not lose the conversion. Downloading tries again and explains it.
            for (const url of [data.stereo_url, data.video_url]) if (url) await fitReddit(fits, url).catch(() => {});
        }
        if (item.viewUrl) URL.revokeObjectURL(item.viewUrl);
        Object.assign(item, {
            fits,
            result: data, made, viewUrl: null, shownKey: key, saved: {key, format, layout: madeLayout}, revision: Date.now(),
            state: data.stopped ? 'stopped' : 'done',
            videos: stereoVideo ? {[madeLayout]: data.video_url} : null,
        });
        if (selected === item) {
            comparing = false;
            showStage();
        }
        // The slider can move during a conversion.
        if (hasStereoPhoto(item) && drawKey(item) !== key) refreshDepth(item);
    } catch (error) {
        item.state = 'error';
        item.error = error.message;
        item.made = null;
        if (selected === item) showStage();
    } finally {
        item.statusUrl = null;
        item.fitting = false;
        render();
    }
}

async function followVideo(item, statusUrl) {
    item.statusUrl = statusUrl;
    render();
    if (stopRequested) stopVideo(item);
    for (let failures = 0; ;) {
        await pause(700);
        let job;
        try {
            job = await (await request(statusUrl, {cache: 'no-store'})).json();
            failures = 0;
        } catch (error) {
            // A brief network interruption should not lose a long conversion.
            if (error.status || ++failures > 5) throw error;
            continue;
        }
        if (job.state === 'error') throw new Error(job.error);
        item.notes = [
            job.batch_fallback && t('batch_fallback', {size: job.batch_fallback}),
            job.gpu_fast_fallback && t('gpu_fallback'),
            job.bf16_unavailable && t('bf16_unavailable'),
        ].filter(Boolean).join(' ');
        if (job.state === 'done') return job;
        item.progress = {done: job.frames_done, total: job.estimated_frames};
        render();
    }
}

async function stopVideo(item) {
    try {
        await request(item.statusUrl + '/stop', {method: 'POST'});
    } catch (error) {
        if (error.status !== 409) {
            stopRequested = false;
            sayError(error);
            render();
        }
    }
}

async function convertPending() {
    for (const item of items) if (needsConversion(item)) item.state = 'queued';
    say(null);
    if (running) {
        render();
        return;
    }
    running = true;
    stopRequested = false;
    follow = true;
    const finished = [];
    let item;
    while (!stopRequested && (item = items.find(candidate => candidate.state === 'queued'))) {
        await convertItem(item);
        finished.push(item);
    }
    for (const waiting of items) {
        if (waiting.state === 'queued') waiting.state = waiting.result ? 'done' : 'ready';
    }
    running = stopRequested = false;
    saveSoon();
    if (finished.length > 1) {
        const done = finished.filter(file => file.state !== 'error').length;
        say('summary', {done, total: finished.length}, done < finished.length);
    } else if (finished[0]?.error) {
        sayError({message: finished[0].error});
    } else if (finished[0]?.notes) {
        message = {text: finished[0].notes};
        showMessage();
    }
    render();
    refreshGpu();
}

// Depth changes redraw a scene that the server still has in memory.
const stereoUrl = (item, depth, extra) =>
    `/api/scenes/${item.result.task_id}/stereo?` + new URLSearchParams({depth_strength: depth / 100, near_limit: $('nearLimit').value, ...extra});

async function refreshDepth(item) {
    if (item.refreshing) return;  // The loop below picks up the latest depth.
    item.refreshing = true;
    const task = item.result.task_id;
    let shown = null;
    try {
        while (shown !== drawKey(item) && item.result?.task_id === task && hasStereoPhoto(item)) {
            const depth = item.depth;
            const key = drawKey(item);
            try {
                const response = await request(stereoUrl(item, depth, {max_side: 1280}));
                const url = URL.createObjectURL(await response.blob());
                if (item.result?.task_id !== task || !items.includes(item)) {
                    URL.revokeObjectURL(url);
                    return;
                }
                if (selected === item && !comparing) await showStereo(url, false);
                if (item.viewUrl) URL.revokeObjectURL(item.viewUrl);
                item.viewUrl = url;
                shown = item.shownKey = key;
                if (message?.key === 'depth_waiting') say(null);
            } catch (error) {
                if (error.status === 429) {
                    say('depth_waiting');
                    await pause(500);
                    continue;
                }
                if (error.status === 404) {
                    item.made = null;
                    say('depth_expired');
                } else {
                    sayError(error);
                }
                return;
            }
        }
    } finally {
        item.refreshing = false;
        saveSoon();
        render();
    }
}

function setDepth(value) {
    defaultDepth = value;
    comparing = false;
    if (selected) {
        selected.depth = value;
        if (hasStereoPhoto(selected) && selected.made) refreshDepth(selected);
    }
    saveSettings();
    render();
}

// Stage --------------------------------------------------------------------------------------------

const wiggleEye = () => Math.floor(performance.now() / WIGGLE_MS) & 1;
let stereoImage = null;
let lastEye = -1;

function draw(canvas, picture, style) {
    const fullWidth = picture.videoWidth || picture.naturalWidth;
    const fullHeight = picture.videoHeight || picture.naturalHeight;
    if (!fullWidth) return;
    const eyeWidth = fullWidth / 2;
    const scale = Math.min(1, VIEW_MAX_WIDTH / eyeWidth);
    const width = Math.round(eyeWidth * scale);
    const height = Math.round(fullHeight * scale);
    const pair = style === 'sbs';
    const canvasWidth = pair ? 2 * width : width;
    if (canvas.width !== canvasWidth || canvas.height !== height) Object.assign(canvas, {width: canvasWidth, height});
    const context = canvas.getContext('2d');
    // `swapped` marks a file that already has the right-eye view on the left.
    const offset = index => (picture.swapped ? 1 - index : index) * eyeWidth;
    const eye = (index, x = 0) => context.drawImage(picture, offset(index), 0, eyeWidth, fullHeight, x, 0, width, height);
    context.globalCompositeOperation = 'source-over';
    if (pair) {
        eye(layout === 'cross' ? 1 : 0);
        eye(layout === 'cross' ? 0 : 1, width);
    } else if (style === 'wiggle') {
        eye(wiggleEye());
    } else {
        // Red from the left eye, green and blue from the right.
        const right = draw.right ??= document.createElement('canvas');
        if (right.width !== width || right.height !== height) Object.assign(right, {width, height});
        const layer = right.getContext('2d');
        layer.globalCompositeOperation = 'source-over';
        layer.drawImage(picture, offset(1), 0, eyeWidth, fullHeight, 0, 0, width, height);
        layer.globalCompositeOperation = 'multiply';
        layer.fillStyle = '#0ff';
        layer.fillRect(0, 0, width, height);
        eye(0);
        context.globalCompositeOperation = 'multiply';
        context.fillStyle = '#f00';
        context.fillRect(0, 0, width, height);
        context.globalCompositeOperation = 'lighter';
        context.drawImage(right, 0, 0);
    }
}

function drawStage() {
    if (comparing) {
        for (const canvas of $('compare').querySelectorAll('canvas')) {
            if (canvas.picture) draw(canvas, canvas.picture, mode === 'original' ? 'sbs' : mode);
        }
    } else if (!$('view').hidden) {
        const picture = canvasSource();
        if (picture) draw($('view'), picture, mode);
    }
}

const isStereoVideo = item => Boolean(item?.videos) && !item.result.video_url.endsWith('.gif');

/** The file for the chosen layout, or the one that exists until the other is made. */
const fullUrl = (item, key) => (key === 'video_url' && item.videos?.[layout]) || item.result[key];

/** The same file, or its smaller copy in Reddit mode. */
function fileUrl(item, key) {
    const url = fullUrl(item, key);
    return ($('reddit').checked && item.fits[url]?.url) || url;
}
const canvasSource = () => hasStereoPhoto(selected) ? stereoImage
    : $('resultVideo').readyState >= 2 ? $('resultVideo') : null;

function animate() {
    requestAnimationFrame(animate);
    const eye = wiggleEye();
    const wiggles = mode === 'wiggle' && eye !== lastEye;
    const plays = !comparing && !$('view').hidden && isStereoVideo(selected) && $('resultVideo').readyState >= 2;
    lastEye = eye;
    if (wiggles || plays) drawStage();
}

async function showStereo(url, swapped) {
    const item = selected;
    const image = new Image();
    image.src = url;
    image.swapped = swapped;
    try { await image.decode(); } catch { return; }
    if (selected !== item) return;
    stereoImage = image;
    drawStage();
}

function setMedia(element, url) {
    if (element.dataset.url === (url ?? '')) return;
    element.dataset.url = url ?? '';
    if (url) element.src = url;
    else element.removeAttribute('src');
    if (element.tagName === 'VIDEO') {
        element.pause();
        element.load();
        if (url && element.id === 'resultVideo') element.play().catch(() => {});
    }
}

/** Load the selected file's media. `showView` then picks what is visible. */
function showStage() {
    const item = selected;
    stereoImage = null;
    const context = $('view').getContext('2d');
    context.clearRect(0, 0, $('view').width, $('view').height);
    $('sourceImage').dataset.failed = $('sourceVideo').dataset.failed = '';
    setMedia($('sourceImage'), item && item.kind !== 'video' ? item.url : null);
    setMedia($('sourceVideo'), item?.kind === 'video' ? item.url : null);
    const clip = item?.result?.video_url && fileUrl(item, 'video_url');
    $('resultVideo').swapped = Boolean(clip) && item.videos?.cross === clip;
    const fresh = clip && clip + '?v=' + item.revision;
    setMedia($('resultImage'), clip?.endsWith('.gif') ? fresh : null);
    setMedia($('resultVideo'), clip && !clip.endsWith('.gif') ? fresh : null);
    if (hasStereoPhoto(item)) {
        if (item.viewUrl) showStereo(item.viewUrl, false);
        else showStereo(item.result.stereo_url + '?v=' + item.revision, item.saved.layout === 'cross');
    }
    showView();
}

function showView() {
    const item = selected;
    const result = item?.result;
    const choices = hasStereoPhoto(item) || isStereoVideo(item) ? MODES : result?.video_url ? ['sbs', 'original'] : [];
    const showResult = Boolean(result) && mode !== 'original';
    const onCanvas = showResult && (hasStereoPhoto(item) || (isStereoVideo(item)
        && (mode !== 'sbs' || $('resultVideo').swapped !== (layout === 'cross'))));
    const source = item?.kind === 'video' ? $('sourceVideo') : $('sourceImage');
    const showSource = Boolean(item) && !showResult;
    const unreadable = showSource && source.dataset.failed;

    $('empty').hidden = Boolean(item);
    $('sourceImage').hidden = !showSource || source !== $('sourceImage') || Boolean(unreadable);
    $('sourceVideo').hidden = !showSource || source !== $('sourceVideo') || Boolean(unreadable);
    $('sourceVideo').controls = item?.state !== 'working';
    if (!showSource) $('sourceVideo').pause();
    $('resultImage').hidden = comparing || !showResult || !$('resultImage').dataset.url;
    $('resultVideo').hidden = comparing || !showResult || !$('resultVideo').dataset.url;
    $('resultVideo').classList.toggle('ghost', onCanvas);
    if (!showResult) $('resultVideo').pause();
    $('view').hidden = comparing || !onCanvas;
    $('view').setAttribute('aria-label', item ? `${item.file.name}, ${t(mode)}` : '');
    $('view').title = onCanvas && isStereoVideo(item) ? t('toggle_play') : '';
    const plyOnly = showResult && result.ply_url && !result.video_url;
    $('stageNote').hidden = !(unreadable || plyOnly);
    $('stageNote').textContent = unreadable ? t('no_preview', {name: item.file.name}) : plyOnly ? t('ply_only') : '';
    $('compare').hidden = !comparing;

    $('modes').hidden = !choices.length;
    for (const button of $('modes').children) {
        const plain = choices.length === 2 && button.dataset.mode === 'sbs';
        button.hidden = !choices.includes(button.dataset.mode);
        button.textContent = t(plain ? 'result' : button.dataset.mode);
        const active = choices.length === 2 ? (mode === 'original' ? 'original' : 'sbs') : mode;
        button.setAttribute('aria-pressed', button.dataset.mode === active);
    }
    $('fullscreen').hidden = !item || !document.fullscreenEnabled;
    drawStage();
}

async function toggleCompare() {
    comparing = !comparing;
    const item = selected;
    if (!comparing) {
        showStage();
        render();
        return;
    }
    const cells = COMPARE_DEPTHS.map(depth => {
        const button = document.createElement('button');
        const canvas = document.createElement('canvas');
        const label = document.createElement('span');
        button.type = 'button';
        button.setAttribute('aria-pressed', depth === item.depth);
        label.textContent = depth + '%';
        button.append(canvas, label);
        button.addEventListener('click', () => {
            setDepth(depth);
            showStage();
        });
        return {button, canvas, depth};
    });
    $('compare').replaceChildren(...cells.map(cell => cell.button));
    showView();
    render();
    try {
        for (const {canvas, depth} of cells) {
            const response = await request(stereoUrl(item, depth, {max_side: 480}));
            if (!comparing || selected !== item) return;
            const url = URL.createObjectURL(await response.blob());
            const image = new Image();
            image.src = url;
            await image.decode();
            URL.revokeObjectURL(url);
            canvas.picture = image;
            drawStage();
        }
    } catch (error) {
        if (selected !== item || !comparing) return;
        comparing = false;
        if (error.status === 404) {
            item.made = null;
            say('depth_expired');
        } else {
            sayError(error);
        }
        showStage();
        render();
    }
}

// Downloads ------------------------------------------------------------------------------------------

/** Make the file for the chosen layout from the finished video. Both versions are kept. */
async function ensureLayout(item) {
    if (item.videos[layout]) return;
    const wanted = layout;
    const videos = item.videos;
    item.swapping ??= (async () => {
        try {
            const name = item.result.video_url.split('/').pop();
            const response = await request(`/api/files/${name}/swap-eyes`, {method: 'POST'});
            videos[wanted] = (await response.json()).video_url;
        } catch (error) {
            if (error.status === 404) item.made = null;
            throw error;
        } finally {
            item.swapping = null;
        }
    })();
    await item.swapping;
}

function setLayout(value) {
    layout = value;
    store('sharp-layout', layout);
    saveSoon();
    render();
    const item = selected;
    if (!item?.videos) return;
    showStage();
    // A canvas cannot play a GIF, so its preview needs the swapped file.
    if (!isStereoVideo(item)) {
        ensureLayout(item).then(() => { if (selected === item) showStage(); }, sayError).then(render);
    }
}

/** Find or make the copy of a file that fits Reddit's limits. `fits` remembers it by URL. */
function fitReddit(fits, url) {
    const fit = fits[url] ??= {};
    fit.done ??= request(`/api/files/${url.split('/').pop()}/reddit`, {method: 'POST'})
        .then(response => response.json())
        .then(data => { fit.url = data.url; })
        .catch(error => {
            fit.done = null;
            throw error;
        });
    return fit.done;
}

async function ensureSaved(item) {
    await ensureDrawn(item);
    if (!$('reddit').checked) return;
    try {
        for (const [key] of resultFiles(item)) {
            if (key !== 'ply_url') await fitReddit(item.fits, fullUrl(item, key));
        }
    } catch (error) {
        if (error.status === 404) item.made = null;
        throw error;
    }
}

/** Write the depth, format, and layout that are on screen before downloading them. */
async function ensureDrawn(item) {
    if (item.videos) return ensureLayout(item);
    const wanted = layout;
    const format = $('imageFormat').value;
    const depth = item.depth;
    const key = drawKey(item);
    if (!hasStereoPhoto(item) || (item.saved.key === key && item.saved.format === format
        && item.saved.layout === wanted)) return;
    try {
        const response = await request(stereoUrl(item, depth, {image_format: format, view_layout: wanted}), {method: 'POST'});
        item.result = await response.json();
        item.fits = {};  // The new picture can have the same URL.
        item.saved = {key, format, layout: wanted};
        item.revision = Date.now();
    } catch (error) {
        if (error.status !== 404) throw error;
        item.made = null;
        throw new Error(t('depth_expired'));
    }
}

function resultFiles(item) {
    const {stereo_url: stereo, ply_url: ply, video_url: video} = item.result ?? {};
    return [
        stereo && ['stereo_url', 'download_stereo'],
        ply && ['ply_url', 'download_ply'],
        video && ['video_url', isPhoto(item) ? 'download_orbit' : video.endsWith('.gif') ? 'download_gif' : 'download_video'],
    ].filter(Boolean);
}

async function download(item, key) {
    say('preparing');
    try {
        await ensureSaved(item);
        const link = document.createElement('a');
        link.href = fileUrl(item, key) + '?' + new URLSearchParams({source_name: item.file.name, v: item.revision});
        link.download = '';
        link.click();
        say(null);
    } catch (error) {
        sayError(error);
    }
    render();
}

const finishedItems = () => items.filter(item => item.result && item.state !== 'working');

const archiveList = () => finishedItems().flatMap(item => resultFiles(item).map(([key]) => (
    {filename: fileUrl(item, key).split('/').pop(), source_name: item.file.name})));

async function finishedFiles() {
    say('preparing');
    for (const item of finishedItems()) await ensureSaved(item);
    say(null);
    render();
    return archiveList();
}

// The extension downloads a batch without asking this page first, so keep its files current.
let saveTimer = 0;
function saveSoon() {
    clearTimeout(saveTimer);
    if (items.length < 2) return;
    saveTimer = setTimeout(async () => {
        if (running) return;  // Saving would wait for the current conversion.
        for (const item of finishedItems()) {
            if (item.made) await ensureSaved(item).catch(() => {});
        }
        render();
    }, 700);
}

async function downloadAll() {
    try {
        $('photoArchiveFiles').value = JSON.stringify(await finishedFiles());
        $('photoArchive').submit();
    } catch (error) {
        sayError(error);
        render();
    }
}

const safeName = name => name.replace(/[<>:"/\\|?*\u0000-\u001f\u007f]/g, '_').trim().replace(/[. ]+$/, '');

async function createFolder(parent, label) {
    for (let number = 1, name = label; ; name = `${label} (${++number})`) {
        try {
            await parent.getDirectoryHandle(name);
        } catch (error) {
            if (error.name === 'NotFoundError') return parent.getDirectoryHandle(name, {create: true});
            if (error.name !== 'TypeMismatchError') throw error;
        }
    }
}

/** Give each file its download name, numbering repeated names. */
function nameFiles(files) {
    const used = new Set();
    return files.map(file => {
        const extension = file.filename.slice(file.filename.lastIndexOf('.'));
        const base = (safeName(file.source_name.replace(/\.[^.]+$/, '')) || 'Output') + ' - Stereo';
        let name = base + extension;
        for (let number = 2; used.has(name.toLowerCase()); number += 1) name = `${base} (${number})${extension}`;
        used.add(name.toLowerCase());
        return {name, url: '/api/files/' + encodeURIComponent(file.filename)};
    });
}

/** Safari and Firefox cannot write to a folder, so download the files one by one. */
async function saveSeparately() {
    const button = $('saveFolder');
    button.disabled = true;
    try {
        const files = nameFiles(await finishedFiles());
        let count = 0;
        for (const [index, {name, url}] of files.entries()) {
            say('downloading', {count: index + 1, total: files.length});
            try {
                const link = document.createElement('a');
                link.href = URL.createObjectURL(await (await request(url)).blob());
                link.download = name;
                link.click();
                setTimeout(() => URL.revokeObjectURL(link.href), 60000);
                count += 1;
            } catch (error) {
                console.warn('Could not download ' + name, error);
            }
            // Safari drops downloads that start too close together.
            await new Promise(resolve => setTimeout(resolve, 400));
        }
        say('downloaded', {count, total: files.length}, count < files.length);
    } catch (error) {
        sayError(error);
    } finally {
        button.disabled = false;
    }
}

async function saveToFolder() {
    if (typeof window.showDirectoryPicker !== 'function') return saveSeparately();
    const button = $('saveFolder');
    button.disabled = true;
    try {
        // The folder picker must open directly from the click.
        const picked = await window.showDirectoryPicker({mode: 'readwrite', startIn: 'downloads', id: 'sharp-exports'});
        const files = nameFiles(await finishedFiles());
        const root = picked.name === 'Stereopair' ? picked : await picked.getDirectoryHandle('Stereopair', {create: true});
        const now = new Date();
        const date = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(part => String(part).padStart(2, '0')).join('-');
        const target = await createFolder(root, `${safeName(folderName) || 'Photos'} - ${date}`);
        const folder = 'Stereopair/' + target.name;
        say('saving', {folder});
        let count = 0;
        for (const {name, url} of files) {
            try {
                const response = await request(url);
                const writable = await (await target.getFileHandle(name, {create: true})).createWritable();
                await response.body.pipeTo(writable);
                count += 1;
            } catch (error) {
                console.warn('Could not save ' + name, error);
            }
        }
        say('saved', {count, total: files.length, folder}, count < files.length);
    } catch (error) {
        if (error.name !== 'AbortError') sayError(error);
    } finally {
        button.disabled = false;
    }
}

// Interface --------------------------------------------------------------------------------------------

function progressText(item) {
    if (item.fitting) return t('fitting');
    if (item.progress?.total) return t('frames', {done: item.progress.done, total: Math.max(item.progress.done, item.progress.total)});
    if (item.progress?.done) return t('frames_open', {done: item.progress.done});
    return t('working');
}

function stateText(item) {
    if (item.state === 'working') return progressText(item);
    if (item.state === 'error') return `${t('failed')}: ${item.error}`;
    if (item.state === 'queued') return t('queued');
    if (item.result && needsConversion(item)) return t('changed');
    return t(item.state);
}

function setBar(bar, item) {
    const total = item.progress?.total;
    bar.classList.toggle('wait', !total);
    bar.firstElementChild.style.width = total ? Math.min(100, item.progress.done / total * 100) + '%' : '';
}

function createRow(item) {
    const row = document.createElement('li');
    const pick = document.createElement('button');
    const thumb = document.createElement('span');
    const picture = document.createElement(item.kind === 'video' ? 'video' : 'img');
    const label = document.createElement('span');
    const name = document.createElement('b');
    const state = document.createElement('small');
    const bar = document.createElement('div');
    const remove = document.createElement('button');
    pick.type = remove.type = 'button';
    pick.className = 'pick';
    thumb.className = 'thumb';
    bar.className = 'bar';
    remove.className = 'remove';
    remove.textContent = '×';
    if (item.kind === 'video') Object.assign(picture, {muted: true, preload: 'metadata', tabIndex: -1});
    else Object.assign(picture, {alt: '', loading: 'lazy', decoding: 'async'});
    picture.addEventListener('error', () => { picture.hidden = true; });
    picture.src = item.url;
    name.textContent = name.title = item.file.name;
    bar.append(document.createElement('i'));
    thumb.append(picture);
    label.append(name, state, bar);
    pick.append(thumb, label);
    row.append(pick, remove);
    pick.addEventListener('click', () => {
        follow = false;
        select(item);
    });
    remove.addEventListener('click', () => removeItem(item));
    Object.assign(row, {pick, state, bar, removeButton: remove});
    return row;
}

function render() {
    const several = items.length > 1;
    const item = selected;
    $('app').classList.toggle('multi', several);
    $('files').hidden = !several;
    $('filesTitle').textContent = t('files_count', {count: items.length});
    for (const file of items) {
        if (!file.row) {
            file.row = createRow(file);
            $('fileList').append(file.row);
        }
        const row = file.row;
        const text = stateText(file);
        row.className = 'file ' + file.state;
        row.pick.setAttribute('aria-current', file === item);
        row.state.textContent = row.state.title = text;
        row.bar.hidden = file.state !== 'working';
        setBar(row.bar, file);
        row.removeButton.disabled = file.state === 'working';
        row.removeButton.setAttribute('aria-label', t('remove', {name: file.file.name}));
    }
    $('clearFiles').disabled = running;
    const finished = items.filter(file => file.result);
    $('photoArchive').hidden = finished.length < 2;
    $('photoArchiveFiles').value = JSON.stringify(archiveList());
    $('photoArchiveFolder').value = folderName;

    const photos = items.some(isPhoto) || !items.length;
    const videos = items.some(file => !isPhoto(file));
    const other = item && !isPhoto(item) ? 'single' : 'scene';
    $('sceneOutput').textContent = t(other);
    for (const button of $('output').children) button.setAttribute('aria-pressed', button.dataset.output === output);
    $('outputHint').textContent = t(output === 'stereo' ? 'hint_stereo' : photos && videos ? 'hint_mixed' : 'hint_' + other);
    $('layoutGroup').hidden = output !== 'stereo';
    for (const button of $('layout').children) button.setAttribute('aria-pressed', button.dataset.layout === layout);
    $('layoutHint').textContent = t('layout_' + layout);
    $('depthGroup').hidden = output !== 'stereo';
    $('photoGroup').hidden = output !== 'stereo' || !photos;
    $('videoGroup').hidden = !videos;
    $('nearLimitGroup').hidden = output !== 'stereo';
    $('videoAdvanced').hidden = !videos;
    $('advancedGroup').hidden = output !== 'stereo' && !videos;
    $('nearLimitValue').textContent = Number($('nearLimit').value).toFixed(1) + '×';
    const depth = item?.depth ?? defaultDepth;
    $('depth').value = depth;
    $('depthValue').textContent = depth + '%';
    $('depth').setAttribute('aria-valuetext', depth + '%');
    for (const button of $('depthSteps').children) button.setAttribute('aria-pressed', Number(button.dataset.depth) === depth);
    $('depthAll').hidden = !several || items.every(file => file.depth === depth);

    const pending = items.filter(needsConversion);
    const again = pending.length && pending.every(file => file.result);
    $('convert').hidden = !pending.length && (running || Boolean(item));
    $('convert').disabled = !pending.length;
    $('convert').textContent = pending.length > 1 ? t('convert_many', {count: pending.length}) : t(again ? 'convert_again' : 'convert');
    const working = items.find(file => file.state === 'working');
    $('stop').hidden = !running || (!working?.statusUrl && !items.some(file => file.state === 'queued') && !stopRequested);
    $('stop').disabled = stopRequested;
    $('stop').textContent = t(stopRequested ? 'stopping' : working?.statusUrl ? 'stop_video' : 'stop');
    $('release').disabled = running;

    const files = item && item.state !== 'working' ? resultFiles(item) : [];
    $('downloads').hidden = !files.length;
    const signatureNow = JSON.stringify([item?.id, files, pending.length > 0, lang]);
    if ($('downloads').dataset.for !== signatureNow) {
        // Rebuild only on a change, so keyboard focus survives progress updates.
        $('downloads').dataset.for = signatureNow;
        $('downloads').replaceChildren(...files.map(([key, label], index) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = !pending.length && !index ? 'btn main' : 'btn';
            button.textContent = t(label);
            button.addEventListener('click', () => download(item, key));
            return button;
        }));
    }
    $('compareButton').hidden = !hasStereoPhoto(item) || item.state === 'working' || !item.made || output !== 'stereo';
    $('compareButton').textContent = t(comparing ? 'compare_close' : 'compare');
    $('work').hidden = item?.state !== 'working';
    if (item?.state === 'working') {
        $('workText').textContent = progressText(item);
        setBar($('workBar'), item);
    }
    showView();
}

async function refreshGpu() {
    try {
        const data = await (await fetch('/api/gpu/status')).json();
        $('gpuDot').classList.toggle('on', data.model_loaded);
        $('gpuText').textContent = data.model_loaded
            ? t('gpu_loaded', {size: ((data.gpu_memory_allocated_mb || 0) / 1024).toFixed(1)}) : t('gpu_idle');
    } catch {
        $('gpuDot').classList.remove('on');
        $('gpuText').textContent = t('gpu_offline');
    }
}

function setLanguage(value) {
    lang = TEXT[value] ? value : 'en';
    store('lang', lang);
    document.documentElement.lang = lang;
    $('language').value = lang;
    for (const element of document.querySelectorAll('[data-i18n]')) element.textContent = t(element.dataset.i18n);
    for (const element of document.querySelectorAll('[data-i18n-label]')) element.setAttribute('aria-label', t(element.dataset.i18nLabel));
    showMessage();
    render();
    refreshGpu();
}

function setUp() {
    const addOption = (select, value, key) => {
        const option = new Option(value, value);
        if (key) option.dataset.i18n = key;
        select.append(option);
    };
    addOption($('outputFps'), 'source', 'source_fps');
    for (const rate of [60, 30, 24, 20, 15, 12, 8, 6, 3, 1]) addOption($('outputFps'), String(rate));
    $('outputFps').value = '20';
    for (let size = 1; size <= 24; size += 1) addOption($('batchSize'), String(size));
    for (const [key, value] of DEPTH_STEPS) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.i18n = key;
        button.dataset.depth = value;
        button.title = value + '%';
        button.addEventListener('click', () => setDepth(value));
        $('depthSteps').append(button);
    }
    for (const name of MODES) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.mode = name;
        button.addEventListener('click', () => {
            mode = name;
            if (mode === 'original') comparing = false;
            else if (canvasSource() === null && selected?.result) showStage();
            render();
            if (isStereoVideo(selected) && mode !== 'original') $('resultVideo').play().catch(() => {});
        });
        $('modes').append(button);
    }

    const chooseFiles = () => $('fileInput').click();
    $('chooseFiles').addEventListener('click', chooseFiles);
    $('addMore').addEventListener('click', chooseFiles);
    $('chooseFolder').addEventListener('click', () => $('folderInput').click());
    $('fileInput').addEventListener('change', event => {
        addFiles(event.target.files);
        event.target.value = '';
    });
    $('folderInput').addEventListener('change', event => {
        const files = [...event.target.files];
        if (files.length) addFiles(files, files[0].webkitRelativePath.split('/')[0]);
        event.target.value = '';
    });
    $('clearFiles').addEventListener('click', () => {
        for (const item of [...items]) removeItem(item);
        folderName = '';
        say(null);
    });
    let dragDepth = 0;
    const hasFiles = event => event.dataTransfer?.types.includes('Files');
    window.addEventListener('dragenter', event => {
        if (hasFiles(event)) document.body.classList.toggle('drag', ++dragDepth > 0);
    });
    window.addEventListener('dragleave', event => {
        if (hasFiles(event)) document.body.classList.toggle('drag', --dragDepth > 0);
    });
    window.addEventListener('dragover', event => { if (hasFiles(event)) event.preventDefault(); });
    window.addEventListener('drop', async event => {
        if (!hasFiles(event)) return;
        event.preventDefault();
        dragDepth = 0;
        document.body.classList.remove('drag');
        try {
            const {files, folder} = await droppedFiles(event.dataTransfer);
            addFiles(files, folder);
        } catch (error) {
            sayError(error);
        }
    });
    window.addEventListener('paste', event => { if (event.clipboardData.files.length) addFiles(event.clipboardData.files); });

    for (const button of $('output').children) {
        button.addEventListener('click', () => {
            output = button.dataset.output;
            saveSettings();
            render();
        });
    }
    for (const button of $('layout').children) button.addEventListener('click', () => setLayout(button.dataset.layout));
    for (const id of SETTINGS) {
        $(id).addEventListener('change', () => {
            saveSettings();
            saveSoon();
            render();
        });
    }
    $('depth').addEventListener('input', event => setDepth(event.target.valueAsNumber));
    $('nearLimit').addEventListener('input', () => {
        if (comparing) {
            comparing = false;
            showStage();
        }
        if (hasStereoPhoto(selected) && selected.made) refreshDepth(selected);
        render();
    });
    $('depthAll').addEventListener('click', () => {
        for (const item of items) item.depth = selected.depth;
        if (hasStereoPhoto(selected) && selected.made) refreshDepth(selected);
        saveSoon();
        render();
    });
    $('convert').addEventListener('click', convertPending);
    $('stop').addEventListener('click', () => {
        stopRequested = true;
        const working = items.find(item => item.state === 'working');
        if (working?.statusUrl) stopVideo(working);
        render();
    });
    $('compareButton').addEventListener('click', toggleCompare);
    $('downloadAll').addEventListener('click', downloadAll);
    $('saveFolder').addEventListener('click', saveToFolder);
    $('fullscreen').addEventListener('click', () => {
        if (document.fullscreenElement) document.exitFullscreen();
        else $('stage').requestFullscreen().catch(sayError);
    });
    $('view').addEventListener('click', () => {
        const video = $('resultVideo');
        if (!isStereoVideo(selected)) return;
        if (video.paused) video.play().catch(() => {});
        else video.pause();
    });
    for (const id of ['sourceImage', 'sourceVideo']) {
        $(id).addEventListener('error', () => {
            if (!$(id).dataset.url) return;
            $(id).dataset.failed = 'yes';
            showView();
        });
    }
    $('release').addEventListener('click', async () => {
        try { await request('/api/gpu/offload', {method: 'POST'}); } catch (error) { sayError(error); }
        refreshGpu();
    });
    $('language').addEventListener('change', event => setLanguage(event.target.value));
    window.addEventListener('beforeunload', event => { if (running) event.preventDefault(); });
    loadSettings();
    if (store('sharp-layout') === 'cross') layout = 'cross';
    setLanguage(store('lang') ?? 'en');
    requestAnimationFrame(animate);
}

setUp();
