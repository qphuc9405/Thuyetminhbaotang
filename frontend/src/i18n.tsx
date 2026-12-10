import { createContext, useContext } from 'react';
import type { ZoneId } from './data';

export type Lang = 'vi' | 'en' | 'zh';
export const LANGS: { id: Lang; label: string; short: string; speech: string }[] = [
  { id: 'vi', label: 'Tiếng Việt', short: 'VI', speech: 'vi-VN' },
  { id: 'en', label: 'English', short: 'EN', speech: 'en-US' },
  { id: 'zh', label: '中文', short: '中', speech: 'zh-CN' },
];

const D = {
  brand: { vi: 'VĨ TUYẾN 17 · DI SẢN SỐ', en: '17TH PARALLEL · DIGITAL HERITAGE', zh: '十七度线 · 数字遗产' },
  map: { vi: 'Bản đồ tổng quan', en: 'Site map', zh: '总览地图' },
  backMap: { vi: 'Quay lại bản đồ', en: 'Back to the map', zh: '返回地图' },
  backHall: { vi: 'Quay lại gian trưng bày', en: 'Back to the hall', zh: '返回展厅' },
  crumbs: { vi: 'Vị trí', en: 'Location', zh: '位置' },
  tools: { vi: 'Công cụ tham quan', en: 'Visit tools', zh: '参观工具' },
  soundOn: { vi: 'Tắt âm thanh', en: 'Mute', zh: '静音' },
  soundOff: { vi: 'Bật âm thanh', en: 'Unmute', zh: '打开声音' },
  fullscreen: { vi: 'Toàn màn hình', en: 'Full screen', zh: '全屏' },
  exitFullscreen: { vi: 'Thoát toàn màn hình', en: 'Exit full screen', zh: '退出全屏' },
  language: { vi: 'Ngôn ngữ', en: 'Language', zh: '语言' },
  chooseLanguage: { vi: 'Chọn ngôn ngữ', en: 'Choose your language', zh: '选择语言' },
  nextStop: { vi: 'Điểm tiếp theo: {x}', en: 'Next stop: {x}', zh: '下一站：{x}' },
  tourRoute: { vi: 'Lộ trình gợi ý', en: 'Suggested route', zh: '推荐路线' },
  visitedCount: { vi: 'Đã tham quan {a}/{b}', en: 'Visited {a}/{b}', zh: '已参观 {a}/{b}' },
  visited: { vi: 'đã tham quan', en: 'visited', zh: '已参观' },
  listenNarration: { vi: 'Nghe thuyết minh', en: 'Listen to the narration', zh: '收听解说' },
  chatDisclaimer: { vi: 'Trợ lý trả lời dựa trên tư liệu đã kiểm chứng; xem nguồn ở cuối mỗi câu trả lời.', en: 'The assistant answers from verified sources; see the sources at the end of each answer.', zh: '助手根据已核实的资料回答；请查看每个回答末尾的来源。' },
  tryAgain: { vi: 'Thử lại', en: 'Try again', zh: '再试一次' },
  rateLimited: { vi: 'Trợ lý đang nhận nhiều câu hỏi cùng lúc nên chưa trả lời kịp. Bạn đợi một chút rồi hỏi lại nhé.', en: 'The assistant is receiving many questions right now. Please wait a moment and ask again.', zh: '助手此刻收到的问题较多，请稍等片刻再提问。' },
  tryAgainIn: { vi: 'Thử lại sau {s} giây', en: 'Try again in {s} s', zh: '{s} 秒后可重试' },
  feedbackUp: { vi: 'Câu trả lời hữu ích', en: 'Helpful answer', zh: '回答有帮助' },
  feedbackDown: { vi: 'Câu trả lời chưa tốt', en: 'Not a good answer', zh: '回答不够好' },
  feedbackThanks: { vi: 'Cảm ơn bạn đã góp ý!', en: 'Thanks for your feedback!', zh: '感谢您的反馈！' },
  dismiss: { vi: 'Đã hiểu', en: 'Got it', zh: '知道了' },
  assistantBusy: { vi: 'Trợ lý đang bận, dưới đây là các đoạn tư liệu liên quan.', en: 'The assistant is busy; here are the related archive excerpts.', zh: '助手正忙，以下是相关的资料节选。' },
  moreTools: { vi: 'Công cụ khác', en: 'More tools', zh: '更多工具' },
  share: { vi: 'Chia sẻ', en: 'Share', zh: '分享' },
  copy: { vi: 'Sao chép liên kết', en: 'Copy link', zh: '复制链接' },
  copied: { vi: 'Đã sao chép liên kết.', en: 'Link copied.', zh: '链接已复制。' },
  copyFail: { vi: 'Không thể sao chép liên kết.', en: 'Could not copy the link.', zh: '无法复制链接。' },
  fullscreenFail: { vi: 'Không thể mở chế độ toàn màn hình trên trình duyệt này.', en: 'Full screen is not available in this browser.', zh: '此浏览器无法全屏。' },
  langChanged: { vi: 'Đã chuyển sang Tiếng Việt', en: 'Switched to English', zh: '已切换为中文' },
  // chat
  askPlaceholder: { vi: 'Hỏi tôi về di tích Vĩ tuyến 17…', en: 'Ask me about the 17th Parallel site…', zh: '向我提问十七度线遗址…' },
  askAbout: { vi: 'Hỏi về {x}…', en: 'Ask about {x}…', zh: '询问关于{x}…' },
  resources: { vi: 'Tư liệu tham quan', en: 'Visit resources', zh: '参观资料' },
  roomArtifacts: { vi: 'Hiện vật nổi bật', en: 'Featured exhibits', zh: '精选展品' },
  askLabel: { vi: 'Câu hỏi tra cứu tư liệu', en: 'Question about the archive', zh: '资料查询问题' },
  chatInsufficient: { vi: 'Chưa đủ tư liệu để trả lời', en: 'Insufficient evidence', zh: '资料不足' },
  chatExcerpts: { vi: 'Đoạn tư liệu liên quan', en: 'Relevant archive excerpts', zh: '相关资料节选' },
  listenAnswer: { vi: 'Nghe câu trả lời', en: 'Listen to answer', zh: '收听回答' },
  voiceUnavailable: { vi: 'Chưa có giọng đọc cho ngôn ngữ này.', en: 'Voice is unavailable for this language.', zh: '此语言的语音暂不可用。' },
  voiceInput: { vi: 'Nhập bằng giọng nói', en: 'Speak your question', zh: '语音输入' },
  send: { vi: 'Gửi câu hỏi', en: 'Send', zh: '发送' },
  searching: { vi: 'Đang soạn câu trả lời từ tư liệu…', en: 'Preparing an answer from the archive…', zh: '正在根据资料生成回答…' },
  drafting: { vi: 'Đang viết… nguồn trích dẫn sẽ được kiểm tra khi viết xong', en: 'Writing… citations will be checked once the answer is complete', zh: '正在撰写……写完后将核对引用来源' },
  chatError: { vi: 'Chưa kết nối được kho tư liệu museum-guide. Hãy chạy backend museum-guide và thử lại.', en: 'Could not reach the museum-guide archive. Please start the museum-guide backend and try again.', zh: '无法连接museum-guide资料库。请启动museum-guide后端后重试。' },
  sources: { vi: 'Nguồn', en: 'Sources', zh: '来源' },
  sourcesFull: { vi: 'Nguồn tư liệu', en: 'Sources', zh: '资料来源' },
  suggestions: { vi: 'Gợi ý câu hỏi', en: 'Try asking', zh: '推荐问题' },
  chatHistory: { vi: 'Hội thoại', en: 'Conversation', zh: '对话' },
  chatHistoryAt: { vi: 'Hội thoại tại {x}', en: 'Conversation at {x}', zh: '在{x}的对话' },
  clearChat: { vi: 'Xoá hội thoại', en: 'Clear conversation', zh: '清除对话' },
  imagesInAnswer: { vi: 'Ảnh tư liệu liên quan – chạm để xem lớn', en: 'Related archive photos – tap to enlarge', zh: '相关档案照片——点击放大' },
  askAssistant: { vi: 'Hỏi trợ lý', en: 'Ask the guide', zh: '问讲解员' },
  newAnswer: { vi: 'có câu trả lời mới', en: 'new answer', zh: '有新回答' },
  askingAbout: { vi: 'Đang hỏi về: {x}', en: 'Asking about: {x}', zh: '正在询问：{x}' },
  switchedTo: { vi: '— Bạn đã chuyển sang: {x} —', en: '— You moved to: {x} —', zh: '— 您已切换到：{x} —' },
  askNarrator: { vi: 'Hỏi {x}', en: 'Ask {x}', zh: '向{x}提问' },
  followUps: { vi: 'Hỏi tiếp', en: 'Ask next', zh: '继续提问' },
  smallTalkReply: { vi: 'Xin chào! Tôi là trợ lý thuyết minh của Khu di tích Đôi bờ Hiền Lương – Bến Hải. Tôi trả lời dựa trên tư liệu đã kiểm chứng của bảo tàng và ghi rõ nguồn. Bạn có thể thử một trong các câu hỏi dưới đây.', en: 'Hello! I am the guide assistant for the Hien Luong – Ben Hai Relic Site. I answer from the museum\'s verified archive and cite my sources. You can try one of the questions below.', zh: '您好！我是贤良—边海两岸遗址的讲解助手。我根据博物馆已核实的资料回答，并注明来源。您可以试试下面的问题。' },
  wholeSite: { vi: 'Toàn khu di tích', en: 'The whole site', zh: '整个遗址' },
  stopListening: { vi: 'Dừng nghe', en: 'Stop listening', zh: '停止聆听' },
  micCloudNote: { vi: 'Nhận dạng giọng nói dùng dịch vụ của trình duyệt.', en: "Speech recognition uses your browser's service.", zh: '语音识别使用浏览器提供的服务。' },
  autoRead: { vi: 'Tự đọc câu trả lời', en: 'Read answers aloud', zh: '自动朗读回答' },
  noSpeechInput: { vi: 'Trình duyệt chưa hỗ trợ nhập câu hỏi bằng giọng nói.', en: 'This browser does not support voice input.', zh: '此浏览器不支持语音输入。' },
  // common
  loading: { vi: 'Đang tải tư liệu…', en: 'Loading…', zh: '正在加载…' },
  retry: { vi: 'Tải lại', en: 'Retry', zh: '重试' },
  loadError: { vi: 'Không tải được tư liệu từ kho museum-guide ({x}). Hãy kiểm tra backend museum-guide đang chạy.', en: 'Could not load data from the museum-guide archive ({x}). Please check that the museum-guide backend is running.', zh: '无法从museum-guide资料库加载数据（{x}）。请确认museum-guide后端正在运行。' },
  close: { vi: 'Đóng', en: 'Close', zh: '关闭' },
  prev: { vi: 'Trước', en: 'Previous', zh: '上一张' },
  next: { vi: 'Sau', en: 'Next', zh: '下一张' },
  zoomIn: { vi: 'Phóng to', en: 'Zoom in', zh: '放大' },
  zoomOut: { vi: 'Thu nhỏ', en: 'Zoom out', zh: '缩小' },
  zoomReset: { vi: 'Vừa khung', en: 'Fit', zh: '适应窗口' },
  enlarge: { vi: 'Xem lớn', en: 'Enlarge', zh: '放大查看' },
  readMore: { vi: 'Đọc tiếp', en: 'Read more', zh: '继续阅读' },
  readLess: { vi: 'Thu gọn', en: 'Show less', zh: '收起' },
  translationNote: { vi: '', en: 'English text translated by the project team.', zh: '中文内容由项目组翻译。' },
  // narration
  play: { vi: 'Phát thuyết minh', en: 'Play narration', zh: '播放解说' },
  pause: { vi: 'Tạm dừng thuyết minh', en: 'Pause narration', zh: '暂停解说' },
  narrationLoading: { vi: 'Đang chuẩn bị giọng đọc…', en: 'Preparing the voice…', zh: '正在准备语音…' },
  browserVoice: { vi: 'Đang dùng giọng đọc cục bộ của trình duyệt.', en: 'Using a local browser voice.', zh: '正在使用浏览器本地语音。' },
  ttsKeyMissing: { vi: 'Chưa cấu hình khóa ElevenLabs. Đang dùng giọng trình duyệt nếu có.', en: 'ElevenLabs API key is missing. Using the browser voice if available.', zh: '尚未配置ElevenLabs密钥，将使用可用的浏览器语音。' },
  ttsAuthError: { vi: 'Khóa ElevenLabs không hợp lệ hoặc thiếu quyền. Đang dùng giọng trình duyệt nếu có.', en: 'ElevenLabs API key is invalid or lacks permission. Using the browser voice if available.', zh: 'ElevenLabs密钥无效或权限不足，将使用可用的浏览器语音。' },
  ttsQuotaExceeded: { vi: 'ElevenLabs đã hết hạn mức. Đang dùng giọng trình duyệt nếu có.', en: 'ElevenLabs quota exceeded. Using the browser voice if available.', zh: 'ElevenLabs配额已用尽，将使用可用的浏览器语音。' },
  ttsConnectionError: { vi: 'Không kết nối được dịch vụ giọng nói. Đang dùng giọng trình duyệt nếu có.', en: 'Cannot connect to the voice service. Using the browser voice if available.', zh: '无法连接语音服务，将使用可用的浏览器语音。' },
  retryVoice: { vi: 'Thử lại giọng đọc', en: 'Retry voice', zh: '重试语音' },
  tapToPlay: { vi: 'Chạm nút phát để nghe thuyết minh.', en: 'Tap play to hear the narration.', zh: '点击播放按钮收听解说。' },
  noVoice: { vi: 'Trình duyệt chưa hỗ trợ đọc thuyết minh.', en: 'This browser cannot read the narration aloud.', zh: '此浏览器无法朗读解说。' },
  // guide
  guideSpeaking: { vi: 'đang thuyết minh', en: 'is speaking', zh: '正在讲解' },
  hideBubble: { vi: 'Ẩn lời hướng dẫn', en: 'Hide the guide', zh: '隐藏讲解' },
  showBubble: { vi: 'Hiện lời hướng dẫn', en: 'Show the guide', zh: '显示讲解' },
  listenAgain: { vi: 'Nghe lại', en: 'Listen again', zh: '再听一遍' },
  // home
  homeKicker: { vi: 'DI TÍCH ĐÔI BỜ HIỀN LƯƠNG – BẾN HẢI', en: 'HIEN LUONG – BEN HAI RELIC SITE', zh: '贤良—边海两岸遗址' },
  homeTitle: { vi: 'Vĩ tuyến 17', en: 'The 17th Parallel', zh: '十七度线' },
  mapNarration: { vi: 'Thuyết minh', en: 'Narration', zh: '语音讲解' },
  mapArchive: { vi: 'Tư liệu', en: 'Archive', zh: '历史档案' },
  mapAssistant: { vi: 'Trợ lý AI', en: 'AI assistant', zh: 'AI 助手' },
  mapPlaces: { vi: 'Địa điểm', en: 'Places', zh: '地点' },
  homeHello: { vi: 'Xin chào!', en: 'Hello!', zh: '您好！' },
  homeIntro: { vi: 'Nghe giới thiệu tổng quan khu di tích', en: 'Hear an introduction to the site', zh: '收听遗址总体介绍' },
  // = home.description trong docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md
  homeIntroText: {
    vi: 'Chào mừng bạn đến Khu di tích quốc gia đặc biệt Đôi bờ Hiền Lương – Bến Hải. Theo Hiệp định Genève ký tháng 7 năm 1954, sông Bến Hải ở vĩ tuyến 17 trở thành giới tuyến quân sự tạm thời, hai bên bờ là khu phi quân sự rộng không quá 5 km mỗi bên. Giới tuyến được dự định chỉ tồn tại tạm thời, nhưng hai miền đã chia cắt hơn hai mươi năm, cho đến ngày thống nhất 30/4/1975. Ngày nay, cầu Hiền Lương là trục nối Kỳ đài ở bờ Bắc với Tượng đài Khát vọng thống nhất ở bờ Nam. Hãy chọn một địa điểm trên bản đồ để nghe câu chuyện của từng nơi.',
    en: 'Welcome to the Hien Luong – Ben Hai Special National Relic Site. Under the Geneva Agreement signed in July 1954, the Ben Hai River at the 17th parallel became a provisional military demarcation line, with a demilitarized zone of no more than 5 km on each bank. The line was meant to be temporary, yet the two halves of the country stayed divided for more than twenty years, until reunification on 30 April 1975. Today, Hien Luong Bridge links the Flag Tower on the north bank with the Aspiration for Reunification Monument on the south bank. Choose a place on the map to hear its story.',
    zh: '欢迎来到贤良—边海两岸特别国家级遗址。根据1954年7月签订的日内瓦协定，北纬17度线上的边海河成为临时军事分界线，两岸各设宽度不超过5公里的非军事区。这条分界线原本只是临时的，但南北两地却分隔了二十多年，直到1975年4月30日国家统一。如今，贤良桥连接着北岸的贤良旗台和南岸的渴望统一纪念碑。请在地图上选择一个地点，收听那里的故事。',
  },
  photos: { vi: 'Hình ảnh tư liệu', en: 'Archive photos', zh: '档案图片' },
  stories: { vi: 'Câu chuyện lịch sử', en: 'Historical stories', zh: '历史故事' },
  seePhotos: { vi: 'Xem ảnh địa điểm', en: 'See photos', zh: '查看图片' },
  hearStory: { vi: 'Nghe câu chuyện', en: 'Hear the story', zh: '收听故事' },
  chooseDestination: { vi: 'Chọn địa điểm tham quan', en: 'Choose a place to visit', zh: '选择参观地点' },
  explore: { vi: 'Khám phá {x}', en: 'Explore {x}', zh: '探索{x}' },
  // zones
  tabStories: { vi: 'Câu chuyện', en: 'Stories', zh: '故事' },
  tabTimeline: { vi: 'Dòng thời gian', en: 'Timeline', zh: '时间线' },
  tabPhotos: { vi: 'Ảnh', en: 'Photos', zh: '图片' },
  history: { vi: 'Lịch sử hình thành', en: 'History', zh: '形成历史' },
  placeNote: { vi: 'Ảnh khu vực lấy từ bộ ảnh của dự án; nội dung lịch sử tổng hợp từ các trang báo, cổng di sản và sách đã ghi nguồn.', en: 'Photos come from the project image set; the history is compiled from the cited newspapers, heritage portal and book.', zh: '地点图片来自项目图库；历史内容综合自所注明的报刊、遗产门户网站和书籍。' },
  bridgeIntro: { vi: 'Cây cầu chứng kiến hơn hai mươi năm chia cắt', en: 'A bridge that witnessed more than twenty years of division', zh: '见证二十多年分隔的桥' },
  flagIntro: { vi: 'Chọi cờ và những người may, vá cờ trên vĩ tuyến', en: 'The flag contest and the people who sewed and mended the flags', zh: '斗旗，以及缝补国旗的人们' },
  bookPage: { vi: 'Sách “Đôi bờ giới tuyến” tr.{x}', en: 'Book “Đôi bờ giới tuyến” p.{x}', zh: '《分界线两岸》第{x}页' },
  // hall
  hallHint: { vi: 'Chạm vào một hiện vật để phóng to và nghe kể chuyện', en: 'Tap an exhibit to zoom in and hear its story', zh: '点击展品即可放大并收听故事' },
  exhibits: { vi: 'Hiện vật trưng bày', en: 'Exhibits', zh: '展品' },
  relatedPhotos: { vi: 'Ảnh tư liệu liên quan', en: 'Related archive photos', zh: '相关档案照片' },
  noArchivePhoto: { vi: 'Chưa có ảnh tư liệu riêng cho hiện vật này – hãy hỏi trợ lý ở thanh chat để tìm thêm.', en: 'No archive photo for this exhibit yet – ask the assistant in the chat bar to find more.', zh: '此展品暂无专门的档案照片——可在聊天栏向助手查询更多。' },
  exhibitOf: { vi: 'Hiện vật {a}/{b}', en: 'Exhibit {a}/{b}', zh: '展品 {a}/{b}' },
  allPhotos: { vi: 'Tất cả ảnh tư liệu trong kho', en: 'All archive photos', zh: '资料库全部照片' },
  allStories: { vi: 'Những mẩu chuyện thú vị', en: 'Remarkable stories', zh: '趣味小故事' },
  askThis: { vi: 'Hỏi thêm về hiện vật này', en: 'Ask more about this exhibit', zh: '进一步询问此展品' },
  qWhy: { vi: '“{x}” gắn với sự kiện nào?', en: 'Which events is “{x}” linked to?', zh: '“{x}”与哪些事件有关？' },
  // nhà trưng bày theo chủ đề
  topicNo: { vi: 'Chủ đề {x}', en: 'Topic {x}', zh: '主题{x}' },
  topicOverview: { vi: 'Giới thiệu chủ đề', en: 'Topic introduction', zh: '主题介绍' },
  relatedItems: { vi: 'Mục tham quan liên quan', en: 'Related exhibit entries', zh: '相关参观条目' },
  topicsNav: { vi: 'Hành trình tham quan', en: 'Visit journey', zh: '参观路线' },
  roomHint: { vi: 'Chạm vào một chủ đề hoặc hiện vật để bắt đầu', en: 'Tap a topic or an exhibit to begin', zh: '点击一个主题或展品开始参观' },
  roomGreeting: { vi: 'Chào mừng bạn đến Nhà trưng bày Vĩ tuyến 17! Phòng được chia thành bốn chủ đề theo dòng lịch sử, từ Hiệp định Genève năm 1954 đến ngày giải phóng Quảng Trị năm 1972. Hãy chạm vào một chủ đề để bắt đầu nhé.', en: 'Welcome to the 17th Parallel Exhibition Hall! The room is divided into four topics in historical order, from the 1954 Geneva Agreement to the liberation of Quang Tri in 1972. Tap a topic to begin.', zh: '欢迎来到十七度线展厅！展厅按历史顺序分为四个主题，从1954年日内瓦协定到1972年广治解放。请点击一个主题开始参观。' },
  backRoom: { vi: 'Về phòng trưng bày', en: 'Back to the hall', zh: '返回展厅' },
  itemsOfTopic: { vi: 'Hiện vật trong chủ đề', en: 'Exhibits in this topic', zh: '本主题展品' },
  needsSource: { vi: 'Cần bổ sung nguồn', en: 'Source needed', zh: '需补充来源' },
  needsSourceLong: { vi: 'Hiện vật này có trong danh mục nhưng chưa có đủ tư liệu gốc. Nội dung dưới đây chỉ gồm phần đã có nguồn.', en: 'This exhibit is on the list but lacks original documentation. The text below includes only what is sourced.', zh: '此展品列在清单中，但原始资料不足。以下内容仅包含有来源的部分。' },
  archivePhotos: { vi: 'Hình ảnh tư liệu', en: 'Archive photos', zh: '档案图片' },
  photoAtSource: { vi: 'Xem ảnh tại bài báo nguồn', en: 'See photos in the source article', zh: '在来源文章中查看照片' },
  illustration: { vi: 'Không gian và hiện vật vẽ trong ảnh là hình minh hoạ.', en: 'The room and objects in the picture are illustrations.', zh: '画面中的空间和展品为示意图。' },
  enterTopic: { vi: 'Vào chủ đề', en: 'Enter topic', zh: '进入主题' },
  itemOf: { vi: '{a}/{b}', en: '{a}/{b}', zh: '{a}/{b}' },
  introTitle: { vi: 'Tượng Chủ tịch Hồ Chí Minh', en: 'Statue of President Ho Chi Minh', zh: '胡志明主席雕像' },
  // Trang khu "trợ lý ảo toàn màn hình" (Cầu, Kỳ đài, Tượng đài, Nhà Liên hợp)
  bankRiver: { vi: 'Bờ sông Bến Hải', en: 'Ben Hai riverbank', zh: '边海河畔' },
  bankNorth: { vi: 'Bờ Bắc', en: 'North bank', zh: '北岸' },
  bankSouth: { vi: 'Bờ Nam', en: 'South bank', zh: '南岸' },
  listenZone: { vi: 'Nghe thuyết minh khu này', en: 'Listen to this area', zh: '收听本区解说' },
  toolMap: { vi: 'Bản đồ', en: 'Map', zh: '地图' },
  toolListen: { vi: 'Nghe', en: 'Listen', zh: '收听' },
  toolZoom: { vi: 'Phóng to', en: 'Expand', zh: '全屏' },
  toolSound: { vi: 'Âm thanh', en: 'Sound', zh: '声音' },
  nextShort: { vi: 'Điểm tiếp: {x}', en: 'Next: {x}', zh: '下一站：{x}' },
  zoneMenu: { vi: 'Tư liệu của khu', en: 'Area resources', zh: '本区资料' },
  railPhotos: { vi: 'Ảnh tư liệu', en: 'Archive photos', zh: '档案图片' },
  railBackMap: { vi: 'Về bản đồ', en: 'Back to map', zh: '回到地图' },
  account: { vi: 'Tài khoản', en: 'Account', zh: '账户' },
  accountProfile: { vi: 'Thông tin cá nhân', en: 'Personal information', zh: '个人信息' },
  accountTickets: { vi: 'Vé & lượt còn lại', en: 'Tickets & remaining visits', zh: '门票与剩余次数' },
  accountReplay: { vi: 'Xem lại lời chào & video', en: 'Replay the welcome & video', zh: '重看欢迎词与视频' },
  accountAdmin: { vi: 'Bảng quản trị', en: 'Admin panel', zh: '管理面板' },
  logout: { vi: 'Đăng xuất', en: 'Sign out', zh: '退出登录' },
  accountTimeLeft: { vi: 'Còn {x}', en: '{x} left', zh: '剩余 {x}' },
  meterActive: { vi: 'Lượt đang sử dụng', en: 'Current visit', zh: '当前参观' },
  meterLeft: { vi: 'Thời gian còn lại', en: 'Time left', zh: '剩余时间' },
  meterPercent: { vi: 'Phần trăm thời gian còn lại', en: 'Percentage of time left', zh: '剩余时间百分比' },
  meterSummary: { vi: '{p}% thời gian · Còn {n} lượt dự phòng hôm nay', en: '{p}% of time · {n} spare visits left today', zh: '剩余 {p}% 时间 · 今天还有 {n} 次备用参观' },
  meterEndSoon: { vi: 'Lượt tham quan sắp kết thúc.', en: 'Your visit is about to end.', zh: '参观即将结束。' },
  meterUnderMinute: { vi: 'Bạn còn dưới một phút tham quan.', en: 'Less than a minute of your visit is left.', zh: '参观时间已不足一分钟。' },
  meterAutoNext: { vi: 'Lượt tiếp theo sẽ tự động được sử dụng.', en: 'Your next visit will start automatically.', zh: '下一次参观将自动开始。' },
  meterBackToTickets: { vi: 'Bạn sẽ trở về trang vé khi hết giờ.', en: 'You will return to the tickets page when time is up.', zh: '时间结束后将返回门票页面。' },
  meterIdle: { vi: 'Chưa bắt đầu lượt tham quan', en: 'No visit started yet', zh: '尚未开始参观' },
  meterAdmin: { vi: 'Quyền quản trị · không giới hạn lượt', en: 'Admin access · unlimited visits', zh: '管理员权限 · 不限次数' },
  // Nhà trưng bày dạng trợ lý ảo toàn màn hình
  galleryHall: { vi: 'Gian trưng bày', en: 'Exhibition hall', zh: '展厅' },
  insideHall: { vi: 'Nhà trưng bày · Bên trong', en: 'Exhibition hall · Inside', zh: '展厅 · 内部' },
  fourTopics: { vi: 'Bốn chủ đề trưng bày', en: 'Four exhibition themes', zh: '四个展览主题' },
  topicOfN: { vi: 'Chủ đề {a}/{b}', en: 'Topic {a}/{b}', zh: '主题 {a}/{b}' },
  listenTopicStory: { vi: 'Nghe câu chuyện chủ đề', en: 'Listen to the topic story', zh: '收听主题故事' },
  listenStory: { vi: 'Nghe câu chuyện', en: 'Listen to the story', zh: '收听故事' },
  askExhibit: { vi: 'Hỏi về hiện vật', en: 'Ask about this exhibit', zh: '询问此展品' },
  photoCount: { vi: '{x} ảnh tư liệu', en: '{x} archive photos', zh: '{x}张档案照片' },
  sourcePending: { vi: 'Đang bổ sung nguồn', en: 'Sources being added', zh: '来源补充中' },
  noPhotoYet: { vi: 'Chưa có ảnh tư liệu', en: 'No archive photo yet', zh: '暂无档案照片' },
  partlyUnsourced: { vi: 'Một phần chưa đủ nguồn', en: 'Partly unsourced', zh: '部分内容来源不足' },
  morePhotos: { vi: '+{x} ảnh', en: '+{x} photos', zh: '+{x}张' },
  moreSources: { vi: '+{x} nguồn', en: '+{x} sources', zh: '+{x}个来源' },
  mainHall: { vi: 'Gian chính', en: 'Main hall', zh: '主厅' },
  backToExhibit: { vi: 'Quay lại hiện vật', en: 'Back to the exhibit', zh: '返回展品' },
  showChat: { vi: 'Xem hội thoại ({x})', en: 'Show conversation ({x})', zh: '查看对话（{x}）' },
  hallPhotosNote: { vi: 'Ảnh ở gian khánh tiết và ảnh đại diện của bốn chủ đề.', en: 'Photos from the reception hall and the cover photo of each of the four themes.', zh: '礼宾厅照片及四个主题的代表照片。' },
} as const;

export type Key = keyof typeof D;
export const KEYS = Object.keys(D) as Key[];

export function tr(lang: Lang, key: Key, vars?: Record<string, string | number>): string {
  let s: string = D[key][lang] || D[key].vi;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

/** Chọn bản dịch từ object {vi, en, zh}; thiếu thì lùi về vi. */
export function pick<T>(m: Partial<Record<Lang, T>> | null | undefined, lang: Lang): T | undefined {
  if (!m) return undefined;
  return (m[lang] ?? m.vi) as T | undefined;
}

export type ZoneText = { title: Record<Lang, string>; short: Record<Lang, string>; description: Record<Lang, string>; highlights: Record<Lang, string[]> };

// Nguyên văn từ docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md (title, short, description, highlights) – không tự dịch lại.
export const ZONE_TEXT: Record<ZoneId, ZoneText> = {
  bridge: {
    title: { vi: 'Cầu Hiền Lương', en: 'Hien Luong Bridge', zh: '贤良桥' },
    short: { vi: 'Cây cầu hai màu sơn nối đôi bờ giới tuyến', en: 'The two-coloured bridge across the dividing line', zh: '横跨分界线的双色桥' },
    description: { vi: 'Cầu Hiền Lương bắc qua sông Bến Hải, đúng nơi giới tuyến quân sự tạm thời đi qua sau năm 1954. Cây cầu chứng kiến thời chia cắt là cầu do công binh Pháp bắc lại năm 1952, dài 178 m, gồm 7 nhịp thép, mặt lát ván gỗ. Sau Hiệp định Genève, cầu bị chia đôi ở chính giữa: nửa phía Bắc có 450 tấm ván, nửa phía Nam có 444 tấm. Cuối năm 1958, phía Bắc đề nghị sơn cả cầu một màu nhưng không được đáp lại; đến tháng 1 năm 1959, mỗi nửa cầu mang một màu riêng. Trong chiến tranh, cầu bị bom Mỹ đánh sập. Cây cầu khách đi qua hôm nay được phục dựng theo thiết kế năm 1952, khánh thành năm 2008, với lan can hai màu xanh và vàng gợi lại ký ức chia cắt.', en: 'Hien Luong Bridge spans the Ben Hai River exactly where the provisional military demarcation line ran after 1954. The bridge that witnessed the division was rebuilt by French army engineers in 1952: 178 m long, with 7 steel spans and a wooden plank deck. After the Geneva Agreement it was split down the middle, with 450 planks on the northern half and 444 on the southern half. In late 1958 the North proposed painting the whole bridge one colour but received no reply; by January 1959 each half had its own colour. During the war the bridge was destroyed by American bombs. The bridge visitors cross today was rebuilt to the 1952 design and opened in 2008; its blue and yellow railings recall the years of division.', zh: '贤良桥横跨边海河，正位于1954年后临时军事分界线经过的地方。见证分裂岁月的这座桥由法国工兵于1952年重建，全长178米，共7孔钢桁架，桥面铺木板。日内瓦协定之后，桥从正中被一分为二：北半部有450块木板，南半部有444块。1958年底，北方提议将整座桥漆成同一种颜色，但未获回应；到1959年1月，两半桥各自漆上了不同的颜色。战争期间，桥被美军炸毁。游客今天走过的桥按照1952年的设计复建，于2008年落成，蓝黄两色的栏杆唤起人们对分裂岁月的记忆。' },
    highlights: { vi: ['Vạch giữa cầu, nơi từng là ranh giới hai miền', 'Câu chuyện "cây cầu hai màu sơn" (1958–1959)', 'Đổi bờ ngày chẵn, ngày lẻ giữa đồn Hiền Lương và đồn Xuân Hòa', 'Bưu thiếp "năm dòng chữ" gửi người thân qua cầu'], en: ['The line in the middle of the bridge that once divided the two zones', 'The story of the two-coloured bridge (1958–1959)', 'Changing banks on even and odd days between the Hien Luong and Xuan Hoa posts', 'The five-line postcards sent to relatives across the bridge'], zh: ['桥中央曾划分南北的分界线', '“双色桥”的故事（1958–1959）', '贤良哨所与春和哨所逢双日、单日互换河岸', '经桥传递给亲人的“五行字”明信片'] },
  },
  museum: {
    title: { vi: 'Nhà trưng bày Vĩ tuyến 17', en: '17th Parallel Exhibition Hall', zh: '十七度线展厅' },
    short: { vi: 'Tư liệu, hiện vật về hơn hai mươi năm giới tuyến', en: 'Documents and artefacts from two decades of division', zh: '二十余年分界岁月的资料与文物' },
    description: { vi: 'Nhà trưng bày "Vĩ tuyến 17 và khát vọng thống nhất" kể lại lịch sử đôi bờ Hiền Lương – Bến Hải qua ảnh, tài liệu và hiện vật. Ở gian khánh tiết có tượng Chủ tịch Hồ Chí Minh và mảng phù điêu. Gian trưng bày chính chia thành bốn chủ đề nối tiếp nhau: Hiệp định Genève và sự hình thành giới tuyến; cuộc đấu tranh của quân dân Vĩnh Linh nơi tuyến đầu; cuộc đấu tranh của đồng bào phía Nam vĩ tuyến 17; và vùng giới tuyến sau ngày giải phóng Quảng Trị năm 1972. Trong số hiện vật có hình ảnh người mẹ vá cờ, một ngôi sao bằng đồng và chiếc loa phát thanh gợi lại "cuộc chiến âm thanh" hai bờ. Đây là nơi nên ghé đầu tiên để nắm bối cảnh trước khi ra cầu và kỳ đài.', en: 'The exhibition "The 17th Parallel and the Aspiration for Reunification" tells the history of the Hien Luong – Ben Hai banks through photographs, documents and artefacts. The reception hall holds a statue of President Hồ Chí Minh and a relief panel. The main hall follows four themes in sequence: the Geneva Agreement and the creation of the demarcation line; the struggle of the people and soldiers of Vinh Linh on the front line; the struggle of the people south of the 17th parallel; and the border area after the liberation of Quang Tri in 1972. Among the artefacts are an image of a mother mending the flag, a bronze star and a loudspeaker that recalls the "battle of sound" between the two banks. It is the best place to start, to understand the background before visiting the bridge and the Flag Tower.', zh: '展览“十七度线与统一的渴望”通过照片、文献和文物讲述贤良—边海两岸的历史。礼宾厅内有胡志明主席塑像和浮雕。主展厅依次分为四个主题：日内瓦协定与分界线的形成；永灵军民在前线的斗争；十七度线以南人民的斗争；以及1972年广治解放后的分界地区。展品中有母亲缝补国旗的画面、一颗铜星和一只广播喇叭，让人回想起两岸之间的“声音之战”。建议首先参观这里，了解历史背景后再去桥和旗台。' },
    highlights: { vi: ['Gian khánh tiết với tượng Chủ tịch Hồ Chí Minh và phù điêu', 'Bốn chủ đề: Dòng sông chia cắt, Lũy thép tuyến đầu, Nam Bắc một nhà, Ngày đôi bờ sum họp', 'Hệ thống loa: bờ Bắc có 5 cụm trên khoảng 1.500 m, mỗi cụm 24 loa, hoạt động đến năm 1965', 'Đò vượt sông và du kích bờ Nam (chủ đề 3)'], en: ['The reception hall with the statue of President Hồ Chí Minh and a relief', 'Four themes: The dividing river, Steel rampart at the front line, North and South, one family, The two banks reunited', 'The loudspeakers: 5 clusters of 24 speakers each along about 1,500 m of the north bank, in use until 1965', 'Ferries and southern guerrillas (theme 3)'], zh: ['设有胡志明主席塑像与浮雕的礼宾厅', '四个主题：分隔的河流、前线钢铁堡垒、南北一家、两岸团聚', '广播喇叭：北岸约1500米内设5组，每组24只，一直使用到1965年', '渡船与南岸游击队（主题3）'] },
  },
  flag: {
    title: { vi: 'Kỳ đài Hiền Lương', en: 'Hien Luong Flag Tower', zh: '贤良旗台' },
    short: { vi: 'Cột cờ bờ Bắc và cuộc chọi cờ trên giới tuyến', en: 'The north-bank flagpole and the flag contest', zh: '北岸旗杆与分界线上的“斗旗”' },
    description: { vi: 'Kỳ đài Hiền Lương nằm ở bờ Bắc sông Bến Hải, sát đầu cầu. Từ năm 1954, hai bờ giới tuyến diễn ra một cuộc "chọi cờ" bền bỉ. Phía Bắc dựng cột cờ đầu tiên cao 12 m ngày 8/10/1954. Phía Nam xây cột thép 25 m năm 1956, phía Bắc lắp trụ thép 32 m năm 1957, năm 1961 phía Nam nâng cột lên 35 m. Năm 1962, phía Bắc dựng trụ thép ống cao 38,6 m, treo lá cờ rộng 134 m², và sách kể người bờ Nam ở cách 6–8 km vẫn nhìn thấy lá cờ. Gió biển làm cờ rách liên tục: từ năm 1956 đến 1967, phía Bắc đã dùng 267 lá cờ. Ngày 2/8/1967, cột cờ bị bom đạn Mỹ đánh gãy, nhưng ngay hôm sau một cột cờ bằng gỗ đã được dựng lên để cờ tiếp tục tung bay.', en: 'Hien Luong Flag Tower stands on the north bank of the Ben Hai River, right by the bridge. From 1954 the two banks waged a long-running "flag contest". The North raised its first flagpole, 12 m tall, on 8 October 1954. The South built a 25 m steel pole in 1956, the North put up a 32 m steel mast in 1957, and in 1961 the South raised its pole to 35 m. In 1962 the North erected a 38.6 m steel-tube mast flying a flag of 134 m²; the book says people on the south bank could see it from 6–8 km away. Sea winds kept tearing the flags: between 1956 and 1967 the North used 267 flags. On 2 August 1967 the mast was brought down by American bombing, but the very next day a wooden pole went up so the flag could keep flying.', zh: '贤良旗台位于边海河北岸，紧挨桥头。从1954年起，分界线两岸展开了一场持久的“斗旗”。1954年10月8日，北方竖起第一根旗杆，高12米。南方于1956年建起25米高的钢旗杆，北方于1957年立起32米高的钢管旗杆，1961年南方又把旗杆加高到35米。1962年，北方竖起高38.6米的钢管旗杆，悬挂面积134平方米的国旗；书中记载，南岸6至8公里外的人们仍能看见这面旗。海风不断把旗吹破：1956年至1967年间，北方共用了267面国旗。1967年8月2日，旗杆被美军炸断，但第二天一根木制旗杆就立了起来，让国旗继续飘扬。' },
    highlights: { vi: ['Cuộc chọi cờ: từ 12 m lên 38,6 m (1954–1962)', 'Mẹ Ngô Thị Diệm ở lại khâu vá cờ, được phong Anh hùng Lực lượng vũ trang nhân dân năm 2007', 'Ông Nguyễn Đức Lãng may gần 30 lá cờ mỗi năm, từ năm 1965 may trong hầm trú ẩn', 'Đêm cột cờ gãy (2–3/8/1967)'], en: ['The flag contest: from 12 m to 38.6 m (1954–1962)', 'Mother Ngô Thị Diệm, who stayed to mend the flags, named Hero of the People\'s Armed Forces in 2007', 'Mr Nguyễn Đức Lãng, who sewed nearly 30 flags a year, working in a shelter from 1965', 'The night the flagpole fell (2–3 August 1967)'], zh: ['“斗旗”：从12米到38.6米（1954–1962）', '吴氏艳母亲留下来缝补国旗，2007年被授予人民武装力量英雄称号', '阮德朗先生每年缝制近30面国旗，1965年起在防空洞里缝制', '旗杆倒下的那一夜（1967年8月2–3日）'] },
  },
  monument: {
    title: { vi: 'Tượng đài Khát vọng thống nhất', en: 'Aspiration for Reunification Monument', zh: '渴望统一纪念碑' },
    short: { vi: 'Người mẹ bờ Nam hướng về phía Bắc chờ đoàn tụ', en: 'A southern mother facing north, awaiting reunion', zh: '南岸母亲面向北方，盼望团圆' },
    description: { vi: 'Cụm tượng đài Khát vọng thống nhất nằm ở bờ Nam sông Bến Hải, phía Đông Quốc lộ 1A, trên khuôn viên khoảng 2.700 m². Đây là điểm cuối phía Nam của trục di tích, đối diện Kỳ đài qua cầu Hiền Lương. Tượng tạc bằng đá xanh Thanh Hóa, gồm hình người mẹ miền Nam cao 7,7 m và người con cao 5,5 m, hướng về bờ Bắc. Phía sau là những tàu lá dừa nước, loài cây quen thuộc của miền Nam. Bệ đài có mảng phù điêu ghép từ nhiều khối đá. Tượng đài là một hạng mục trong dự án tôn tạo bờ Nam năm 2005. Hình tượng thể hiện nỗi mong chờ của những gia đình chỉ cách nhau một dòng sông chưa đầy 100 m mà phải xa cách hơn hai mươi năm, và niềm tin vào ngày đất nước thống nhất.', en: 'The Aspiration for Reunification Monument stands on the south bank of the Ben Hai River, east of National Highway 1A, on grounds of about 2,700 m². It is the southern end of the site\'s axis, facing the Flag Tower across Hien Luong Bridge. Carved from Thanh Hoa blue stone, it shows a southern mother 7.7 m tall and her child 5.5 m tall, facing the north bank. Behind them rise nipa palm fronds, a plant familiar in the South. The base carries a relief assembled from many stone blocks. The monument was part of the 2005 project to restore the south bank. It expresses the longing of families separated for more than twenty years by a river less than 100 m wide, and their faith in the day the country would be reunited.', zh: '渴望统一纪念碑群位于边海河南岸、1A号国道东侧，占地约2700平方米。这里是遗址轴线的南端，隔着贤良桥与北岸的旗台相望。雕像以清化青石雕成，表现一位高7.7米的南方母亲和高5.5米的孩子，面向北岸。他们身后是南方常见的水椰叶。基座上有由多块石材拼成的浮雕。纪念碑是2005年南岸修缮工程的一部分。雕像表达了被一条宽不到100米的河流分隔二十多年的家庭的思念，以及对国家统一之日的信念。' },
    highlights: { vi: ['Người mẹ và con hướng về bờ Bắc, nơi có người thân', 'Lá dừa nước làm nền, biểu tượng miền Nam', 'Phù điêu đá trên bệ đài', 'Từ đây nhìn qua cầu thấy Kỳ đài bờ Bắc'], en: ['Mother and child facing the north bank, where their loved ones were', 'Nipa palm fronds as a backdrop, a symbol of the South', 'The stone relief on the base', 'From here you can see the Flag Tower across the bridge'], zh: ['母子面向亲人所在的北岸', '以水椰叶为背景，象征南方', '基座上的石浮雕', '从这里可以隔桥望见北岸的旗台'] },
  },
  union: {
    title: { vi: 'Nhà Liên hợp', en: 'Joint Commission House', zh: '联合委员会会所' },
    short: { vi: 'Nơi đại diện hai bên họp giao ban thời giới tuyến', en: 'Where both sides held their joint meetings', zh: '双方代表举行联席会议的地方' },
    description: { vi: 'Để thi hành Hiệp định Genève, tháng 8 năm 1954, Ban Liên hiệp khu phi quân sự được thành lập, gồm đại diện quân sự của hai bên, làm việc dưới sự giám sát của Tổ Quốc tế 76 để giải quyết các vụ việc trong khu phi quân sự. Theo hiệp định, ai muốn qua giới tuyến đều phải được Ban Liên hợp cho phép. Nhà Liên hợp ở bờ Bắc là nơi diễn ra những cuộc họp giao ban ấy. Công trình hiện nay được phục dựng theo nguyên mẫu cũ: nhà sàn bốn mái, mặt tiền hướng ra Quốc lộ 1A, bên trong chia ba khu. Khu giữa gồm bốn gian liên thông là phòng họp giao ban, nội thất tái hiện một cuộc họp của hai bên dưới sự giám sát của Tổ Quốc tế 76. Năm 2025, nhà được hạ giải từ mái đến sàn để tu bổ các cấu kiện gỗ.', en: 'To implement the Geneva Agreement, a Joint Commission for the demilitarized zone was set up in August 1954, made up of military representatives of both sides and working under the supervision of International Team 76 to settle incidents in the zone. Under the agreement, anyone wishing to cross the demarcation line needed the Joint Commission\'s permission. The Joint Commission House on the north bank is where those regular meetings took place. The present building was rebuilt to the original model: a four-roofed stilt house facing National Highway 1A, divided inside into three sections. The central section, four connected bays, was the meeting room; its interior recreates a meeting of the two sides under the supervision of International Team 76. In 2025 the house was dismantled from roof to floor so its wooden parts could be repaired.', zh: '为执行日内瓦协定，1954年8月成立了非军事区联合委员会，由双方军事代表组成，在第76国际小组的监督下处理非军事区内发生的事件。根据协定，任何人要越过分界线都必须得到联合委员会的许可。北岸的联合委员会会所就是举行这些例行会议的地方。现在的建筑按原样复建：四坡顶高脚屋，正面朝向1A号国道，内部分为三个区域。中间区域由四间相通的房间组成，是当年的会议室，室内重现了双方在第76国际小组监督下开会的场景。2025年，会所从屋顶到地板被拆解，以修缮木构件。' },
    highlights: { vi: ['Phòng họp giao ban tái hiện bàn họp của hai bên và Tổ Quốc tế 76', 'Kiến trúc nhà sàn bốn mái phục dựng theo nguyên mẫu', 'Ban Liên hợp quyết định ai được qua giới tuyến trên cầu Hiền Lương'], en: ['The recreated meeting room with the two sides and International Team 76', 'The four-roofed stilt house rebuilt to the original model', 'The Joint Commission decided who could cross the line on Hien Luong Bridge'], zh: ['重现双方与第76国际小组会谈场景的会议室', '按原样复建的四坡顶高脚屋', '联合委员会决定谁可以经贤良桥越过分界线'] },
  },
};

export const LangContext = createContext<Lang>('vi');
export function useLang() { return useContext(LangContext); }
export function useT() {
  const lang = useLang();
  return (key: Key, vars?: Record<string, string | number>) => tr(lang, key, vars);
}
