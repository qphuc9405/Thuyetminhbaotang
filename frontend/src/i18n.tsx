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
  listenNarration: { vi: 'Nghe thuyết minh', en: 'Listen to the narration', zh: '收听解说' },
  chatDisclaimer: { vi: 'Trợ lý trả lời dựa trên tư liệu đã kiểm chứng; xem nguồn ở cuối mỗi câu trả lời.', en: 'The assistant answers from verified sources; see the sources at the end of each answer.', zh: '助手根据已核实的资料回答；请查看每个回答末尾的来源。' },
  tryAgain: { vi: 'Thử lại', en: 'Try again', zh: '再试一次' },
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
  askLabel: { vi: 'Câu hỏi tra cứu tư liệu', en: 'Question about the archive', zh: '资料查询问题' },
  chatInsufficient: { vi: 'Chưa đủ tư liệu để trả lời', en: 'Insufficient evidence', zh: '资料不足' },
  chatExcerpts: { vi: 'Đoạn tư liệu liên quan', en: 'Relevant archive excerpts', zh: '相关资料节选' },
  listenAnswer: { vi: 'Nghe câu trả lời', en: 'Listen to answer', zh: '收听回答' },
  voiceUnavailable: { vi: 'Chưa có giọng đọc cho ngôn ngữ này.', en: 'Voice is unavailable for this language.', zh: '此语言的语音暂不可用。' },
  voiceInput: { vi: 'Nhập bằng giọng nói', en: 'Speak your question', zh: '语音输入' },
  send: { vi: 'Gửi câu hỏi', en: 'Send', zh: '发送' },
  searching: { vi: 'Đang soạn câu trả lời từ tư liệu…', en: 'Preparing an answer from the archive…', zh: '正在根据资料生成回答…' },
  chatError: { vi: 'Chưa kết nối được kho tư liệu museum-guide. Hãy chạy backend museum-guide và thử lại.', en: 'Could not reach the museum-guide archive. Please start the museum-guide backend and try again.', zh: '无法连接museum-guide资料库。请启动museum-guide后端后重试。' },
  sources: { vi: 'Nguồn', en: 'Sources', zh: '来源' },
  sourcesFull: { vi: 'Nguồn tư liệu', en: 'Sources', zh: '资料来源' },
  suggestions: { vi: 'Gợi ý câu hỏi', en: 'Try asking', zh: '推荐问题' },
  chatHistory: { vi: 'Hội thoại', en: 'Conversation', zh: '对话' },
  clearChat: { vi: 'Xoá hội thoại', en: 'Clear conversation', zh: '清除对话' },
  savedChats: { vi: 'Lịch sử trò chuyện', en: 'Chat history', zh: '聊天记录' },
  newChat: { vi: 'Cuộc trò chuyện mới', en: 'New conversation', zh: '新对话' },
  historyEmpty: { vi: 'Chưa có cuộc trò chuyện nào được lưu.', en: 'No saved conversations yet.', zh: '还没有保存的对话。' },
  historyError: { vi: 'Không tải được lịch sử trò chuyện.', en: 'Could not load chat history.', zh: '无法加载聊天记录。' },
  historyLogin: { vi: 'Đăng nhập để lưu và xem lại lịch sử trò chuyện.', en: 'Sign in to save and revisit your chats.', zh: '登录后可保存并查看聊天记录。' },
  historyTurns: { vi: '{n} câu hỏi', en: '{n} questions', zh: '{n} 个问题' },
  historyOpenNow: { vi: 'Đang mở', en: 'Open', zh: '当前' },
  historyDelete: { vi: 'Xoá cuộc trò chuyện này', en: 'Delete this conversation', zh: '删除此对话' },
  historyDeleteAll: { vi: 'Xoá tất cả', en: 'Delete all', zh: '全部删除' },
  historyConfirmAll: { vi: 'Bấm lần nữa để xoá hết', en: 'Click again to delete all', zh: '再点一次全部删除' },
  historyBack: { vi: 'Quay lại hội thoại', en: 'Back to chat', zh: '返回对话' },
  imagesInAnswer: { vi: 'Ảnh tư liệu liên quan – chạm để xem lớn', en: 'Related archive photos – tap to enlarge', zh: '相关档案照片——点击放大' },
  askAssistant: { vi: 'Hỏi trợ lý', en: 'Ask the guide', zh: '问讲解员' },
  askSoldier: { vi: 'Hỏi chú bộ đội', en: 'Ask the soldier guide', zh: '问战士讲解员' },
  askWomanSoldier: { vi: 'Hỏi cô bộ đội', en: 'Ask the soldier guide', zh: '问女战士讲解员' },
  askGuide: { vi: 'Hỏi người thuyết minh', en: 'Ask the guide', zh: '问讲解员' },
  // khung trang khu vực
  galleryChip: { vi: 'KHÔNG GIAN DI SẢN · QUAN SÁT · LẮNG NGHE · TÌM HIỂU', en: 'HERITAGE SPACE · OBSERVE · LISTEN · DISCOVER', zh: '遗产空间 · 观察 · 聆听 · 探索' },
  highlights: { vi: 'Điểm nổi bật', en: 'Highlights', zh: '亮点' },
  tabLookFor: { vi: 'Nên xem', en: 'What to see', zh: '看点' },
  archiveTag: { vi: '(Ảnh tư liệu)', en: '(Archive photo)', zh: '（档案照片）' },
  illustrationTag: { vi: '(Ảnh minh hoạ)', en: '(Illustration)', zh: '（示意图片）' },
  photoPending: { vi: 'Đang bổ sung tư liệu', en: 'Archive photo to be added', zh: '资料正在补充' },
  photoYear: { vi: 'Năm chụp', en: 'Taken in', zh: '拍摄年份' },
  photoAuthor: { vi: 'Tác giả', en: 'Photographer', zh: '作者' },
  photoLicense: { vi: 'Giấy phép', en: 'Licence', zh: '许可' },
  unknown: { vi: 'chưa rõ', en: 'unknown', zh: '不详' },
  unverified: { vi: 'Chưa xác minh', en: 'Not yet verified', zh: '尚未核实' },
  narrationSeek: { vi: 'Vị trí thuyết minh', en: 'Narration position', zh: '解说进度' },
  // tài khoản
  account: { vi: 'Tài khoản', en: 'Account', zh: '账户' },
  accountTitle: { vi: 'Tài khoản của bạn', en: 'Your account', zh: '您的账户' },
  accountClose: { vi: 'Đóng bảng tài khoản', en: 'Close the account panel', zh: '关闭账户面板' },
  accountRunning: { vi: 'Lượt tham quan đang chạy', en: 'Visit in progress', zh: '正在参观' },
  roleAdmin: { vi: 'Quản trị viên', en: 'Administrator', zh: '管理员' },
  roleVisitor: { vi: 'Khách tham quan', en: 'Visitor', zh: '游客' },
  accountPersonal: { vi: 'Tài khoản cá nhân', en: 'Personal account', zh: '个人账户' },
  replayIntro: { vi: 'Xem lại lời chào và video', en: 'Replay the welcome and video', zh: '重看欢迎页和视频' },
  profileLink: { vi: 'Thông tin cá nhân', en: 'Personal details', zh: '个人信息' },
  ticketsLink: { vi: 'Vé và lượt còn lại', en: 'Tickets and remaining visits', zh: '门票和剩余次数' },
  adminLink: { vi: 'Bảng quản trị', en: 'Admin dashboard', zh: '管理后台' },
  signOut: { vi: 'Đăng xuất', en: 'Sign out', zh: '退出登录' },
  meterAdmin: { vi: 'Quyền quản trị · không giới hạn lượt', en: 'Administrator, unlimited visits', zh: '管理员，参观次数不限' },
  meterIdle: { vi: 'Chưa bắt đầu lượt tham quan', en: 'No visit in progress', zh: '尚未开始参观' },
  meterActive: { vi: 'Lượt đang sử dụng', en: 'Current visit', zh: '当前参观' },
  meterLeft: { vi: 'Thời gian còn lại', en: 'Time left', zh: '剩余时间' },
  meterPercent: { vi: 'Phần trăm thời gian còn lại', en: 'Share of time left', zh: '剩余时间百分比' },
  meterSpare: { vi: '{p}% thời gian · Đã dùng {u} · Còn {x} lượt hôm nay', en: '{p}% of the time · {u} used · {x} left today', zh: '剩余 {p}% 时间 · 已用 {u} 次 · 今天还剩 {x} 次' },
  meterMinute: { vi: 'Bạn còn dưới một phút tham quan.', en: 'Less than a minute left.', zh: '参观时间不足一分钟。' },
  meterEnding: { vi: 'Lượt tham quan sắp kết thúc.', en: 'This visit is about to end.', zh: '本次参观即将结束。' },
  meterRenew: { vi: 'Lượt tiếp theo sẽ tự động được sử dụng.', en: 'The next visit starts automatically.', zh: '将自动使用下一次参观。' },
  meterReturn: { vi: 'Bạn sẽ trở về trang vé khi hết giờ.', en: 'You will return to the tickets page when time runs out.', zh: '时间结束后将返回门票页面。' },
  newAnswer: { vi: 'có câu trả lời mới', en: 'new answer', zh: '有新回答' },
  switchedTo: { vi: '— Bạn đã chuyển sang: {x} —', en: '— You moved to: {x} —', zh: '— 您已切换到：{x} —' },
  askNarrator: { vi: 'Hỏi {x}', en: 'Ask {x}', zh: '向{x}提问' },
  followUps: { vi: 'Hỏi tiếp', en: 'Ask next', zh: '继续提问' },
  clarifyPick: { vi: 'Bạn muốn hỏi về', en: 'Did you mean', zh: '您想问的是' },
  goTo: { vi: 'Đi tới', en: 'Go to', zh: '前往' },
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
  // guide
  guideSpeaking: { vi: 'đang thuyết minh', en: 'is speaking', zh: '正在讲解' },
  // home
  homeKicker: { vi: 'DI TÍCH ĐÔI BỜ HIỀN LƯƠNG – BẾN HẢI', en: 'HIEN LUONG – BEN HAI RELIC SITE', zh: '贤良—边海两岸遗址' },
  homeTitle: { vi: 'Vĩ tuyến 17', en: 'The 17th Parallel', zh: '十七度线' },
  mapNarration: { vi: 'Thuyết minh', en: 'Narration', zh: '语音讲解' },
  mapArchive: { vi: 'Tư liệu', en: 'Archive', zh: '历史档案' },
  mapAssistant: { vi: 'Trợ lý AI', en: 'AI assistant', zh: 'AI 助手' },
  mapPlaces: { vi: 'Địa điểm', en: 'Places', zh: '地点' },
  homeIntro: { vi: 'Nghe giới thiệu tổng quan khu di tích', en: 'Hear an introduction to the site', zh: '收听遗址总体介绍' },
  // = home.description trong docs/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md
  homeIntroText: {
    vi: 'Chào mừng bạn đến Khu di tích quốc gia đặc biệt Đôi bờ Hiền Lương – Bến Hải. Theo Hiệp định Genève ký tháng 7 năm 1954, sông Bến Hải ở vĩ tuyến 17 trở thành giới tuyến quân sự tạm thời, hai bên bờ là khu phi quân sự rộng không quá 5 km mỗi bên. Giới tuyến được dự định chỉ tồn tại tạm thời, nhưng hai miền đã chia cắt hơn hai mươi năm, cho đến ngày thống nhất 30/4/1975. Ngày nay, cầu Hiền Lương là trục nối Kỳ đài ở bờ Bắc với Tượng đài Khát vọng thống nhất ở bờ Nam. Hãy chọn một địa điểm trên bản đồ để nghe câu chuyện của từng nơi.',
    en: 'Welcome to the Hien Luong – Ben Hai Special National Relic Site. Under the Geneva Agreement signed in July 1954, the Ben Hai River at the 17th parallel became a provisional military demarcation line, with a demilitarized zone of no more than 5 km on each bank. The line was meant to be temporary, yet the two halves of the country stayed divided for more than twenty years, until reunification on 30 April 1975. Today, Hien Luong Bridge links the Flag Tower on the north bank with the Aspiration for Reunification Monument on the south bank. Choose a place on the map to hear its story.',
    zh: '欢迎来到贤良—边海两岸特别国家级遗址。根据1954年7月签订的日内瓦协定，北纬17度线上的边海河成为临时军事分界线，两岸各设宽度不超过5公里的非军事区。这条分界线原本只是临时的，但南北两地却分隔了二十多年，直到1975年4月30日国家统一。如今，贤良桥连接着北岸的贤良旗台和南岸的渴望统一纪念碑。请在地图上选择一个地点，收听那里的故事。',
  },
  photos: { vi: 'Hình ảnh tư liệu', en: 'Archive photos', zh: '档案图片' },
  stories: { vi: 'Câu chuyện lịch sử', en: 'Historical stories', zh: '历史故事' },
  chooseDestination: { vi: 'Chọn địa điểm tham quan', en: 'Choose a place to visit', zh: '选择参观地点' },
  siteAddressLabel: { vi: 'Địa chỉ Google Maps', en: 'Google Maps address', zh: 'Google 地图地址' },
  siteAddress: { vi: 'Quốc lộ 1A, đôi bờ sông Bến Hải (xã Vĩnh Thành, Vĩnh Linh & xã Trung Hải, Gio Linh, Quảng Trị)', en: 'National Highway 1A, both banks of Ben Hai River (Vinh Thanh, Vinh Linh & Trung Hai, Gio Linh, Quang Tri)', zh: '1A号国道，边海河两岸（广治省永灵县永成社与由灵县中海社）' },
  openGoogleMaps: { vi: 'Mở trên Google Maps', en: 'Open in Google Maps', zh: '在 Google 地图中打开' },
  directionsGoogleMaps: { vi: 'Chỉ đường', en: 'Directions', zh: '路线导航' },
  googleMapsEmbedTitle: { vi: 'Bản đồ Google Maps của {x}', en: 'Google Maps view of {x}', zh: '{x}的 Google 地图' },
  explore: { vi: 'Khám phá {x}', en: 'Explore {x}', zh: '探索{x}' },
  mapBadge: { vi: 'Bản đồ di tích', en: 'Site map', zh: '遗址地图' },
  mapPhotoAlt: { vi: 'Ảnh flycam khu di tích Đôi bờ Hiền Lương – Bến Hải', en: 'Aerial photo of the Hien Luong – Ben Hai relic site', zh: '贤良—边海两岸遗址航拍图' },
  mapRiver: { vi: 'Sông Bến Hải', en: 'Ben Hai River', zh: '边海河' },
  mapNorthBank: { vi: 'Bờ Bắc · Vĩnh Linh', en: 'North bank · Vinh Linh', zh: '北岸 · 永灵' },
  mapSouthBank: { vi: 'Bờ Nam · Gio Linh', en: 'South bank · Gio Linh', zh: '南岸 · 由灵' },
  mapNorth: { vi: 'Hướng Bắc', en: 'North', zh: '北方' },
  routeTitle: { vi: 'Hành trình tham quan', en: 'Your visit', zh: '参观路线' },
  routeAll: { vi: 'Tất cả', en: 'All', zh: '全部' },
  bankNorth: { vi: 'Bờ Bắc', en: 'North bank', zh: '北岸' },
  bankSouth: { vi: 'Bờ Nam', en: 'South bank', zh: '南岸' },
  guidePanelTitle: { vi: 'Trợ lý thuyết minh', en: 'Tour assistant', zh: '讲解助手' },
  guideStart: { vi: 'Nên bắt đầu ở {x} để nắm bối cảnh trước khi ra các điểm khác.', en: 'Start at {x} to get the background before visiting the other places.', zh: '建议从{x}开始，先了解背景再参观其他地点。' },
  // zones
  tabStories: { vi: 'Câu chuyện', en: 'Stories', zh: '故事' },
  tabTimeline: { vi: 'Dòng thời gian', en: 'Timeline', zh: '时间线' },
  tabPhotos: { vi: 'Ảnh', en: 'Photos', zh: '图片' },
  history: { vi: 'Lịch sử hình thành', en: 'History', zh: '形成历史' },
  bridgeIntro: { vi: 'Cây cầu chứng kiến hơn hai mươi năm chia cắt', en: 'A bridge that witnessed more than twenty years of division', zh: '见证二十多年分隔的桥' },
  flagIntro: { vi: 'Chọi cờ và những người may, vá cờ trên vĩ tuyến', en: 'The flag contest and the people who sewed and mended the flags', zh: '斗旗，以及缝补国旗的人们' },
  bookPage: { vi: 'Sách “Đôi bờ giới tuyến” tr.{x}', en: 'Book “Đôi bờ giới tuyến” p.{x}', zh: '《分界线两岸》第{x}页' },
  // hall
  exhibits: { vi: 'Nội dung trưng bày', en: 'Exhibition content', zh: '展陈内容' },
  allPhotos: { vi: 'Tất cả ảnh tư liệu trong kho', en: 'All archive photos', zh: '资料库全部照片' },
  allStories: { vi: 'Những mẩu chuyện thú vị', en: 'Remarkable stories', zh: '趣味小故事' },
  // nhà trưng bày theo chủ đề
  topicOverview: { vi: 'Giới thiệu chủ đề', en: 'Topic introduction', zh: '主题介绍' },
  relatedItems: { vi: 'Mục tham quan liên quan', en: 'Related exhibit entries', zh: '相关参观条目' },
  topicsNav: { vi: 'Hành trình tham quan', en: 'Visit journey', zh: '参观路线' },
  itemsOfTopic: { vi: 'Nội dung trong chủ đề', en: 'Items in this topic', zh: '本主题内容' },
  needsSource: { vi: 'Cần bổ sung nguồn', en: 'Source needed', zh: '需补充来源' },
  needsSourceLong: { vi: 'Mục này có trong danh mục nhưng chưa có đủ tư liệu gốc. Nội dung dưới đây chỉ gồm phần đã có nguồn.', en: 'This item is on the list but lacks original documentation. The text below includes only what is sourced.', zh: '此项列在清单中，但原始资料不足。以下内容仅包含有来源的部分。' },
  photoAtSource: { vi: 'Xem ảnh tại bài báo nguồn', en: 'See photos in the source article', zh: '在来源文章中查看照片' },
  introTitle: { vi: 'Giới thiệu nhà trưng bày', en: 'About the exhibition hall', zh: '展厅介绍' },
  introSubtitle: { vi: 'Trước khi vào bên trong', en: 'Before you go inside', zh: '入内之前' },
  stepOverview: { vi: 'Tổng quan', en: 'Overview', zh: '总览' },
  stepHall: { vi: 'Nhà trưng bày', en: 'Exhibition hall', zh: '展厅' },
  roomNo: { vi: 'Gian {x}', en: 'Room {x}', zh: '第{x}展室' },
  roomCount: { vi: '{x} gian', en: '{x} rooms', zh: '{x}个展室' },
  itemCount: { vi: '{x} mục', en: '{x} items', zh: '{x}项内容' },
  hallChip: { vi: 'BỜ BẮC · {x} GIAN · {y} MỤC', en: 'NORTH BANK · {x} ROOMS · {y} ITEMS', zh: '北岸 · {x}个展室 · {y}项内容' },
  insideHall: { vi: 'Bên trong nhà trưng bày', en: 'Inside the exhibition hall', zh: '展厅内部' },
  itemsInRoom: { vi: 'Nội dung gian {x}', en: 'Items in room {x}', zh: '第{x}展室内容' },
  noItemPhoto: { vi: 'Mục này chưa có ảnh', en: 'No photo for this item yet', zh: '此项暂无照片' },
  factPlace: { vi: 'Vị trí', en: 'Location', zh: '位置' },
  factPlaceValue: { vi: 'Bờ Bắc', en: 'North bank', zh: '北岸' },
  factRooms: { vi: 'Số gian', en: 'Rooms', zh: '展室' },
  enterRoom: { vi: 'Vào xem: {y}', en: 'Go in: {y}', zh: '进入：{y}' },
  tabRooms: { vi: 'Gian trưng bày', en: 'Rooms', zh: '展室' },
  tabItems: { vi: 'Nội dung', en: 'Items', zh: '内容' },
  outsideNorth: { vi: 'Bên ngoài · bờ Bắc', en: 'Outside · north bank', zh: '室外 · 北岸' },
  guideOverviewHint: { vi: 'Chào bạn! Mình đi một vòng bên ngoài trước, rồi vào chủ đề {x} nhé.', en: 'Hello! Let’s take a look outside first, then start with {x}.', zh: '您好！我们先在外面看看，再从“{x}”开始。' },
  guideRoomHint: { vi: 'Chủ đề này có {y}. Bấm vào ô để xem ảnh và nghe kể.', en: 'This topic has {y}. Choose an item to see its photo and hear its story.', zh: '本主题有{y}。点击条目即可看图、听讲解。' },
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

export type ZoneText = { title: Record<Lang, string>; short: Record<Lang, string>; address: Record<Lang, string>; description: Record<Lang, string>; highlights: Record<Lang, string[]> };

// Nguyên văn từ docs/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md (title, short, description, highlights) – không tự dịch lại.
export const ZONE_TEXT: Record<ZoneId, ZoneText> = {
  bridge: {
    title: { vi: 'Cầu Lịch sử Hiền Lương', en: 'Historic Hien Luong Bridge', zh: '贤良历史桥' },
    short: { vi: 'Cây cầu hai màu sơn nối đôi bờ giới tuyến', en: 'The two-coloured bridge across the dividing line', zh: '横跨分界线的双色桥' },
    address: { vi: 'Quốc lộ 1A, bắc qua sông Bến Hải (Vĩnh Linh – Gio Linh, Quảng Trị)', en: 'National Highway 1A, across Ben Hai River (Vinh Linh – Gio Linh, Quang Tri)', zh: '1A号国道，横跨边海河（广治省永灵县—由灵县）' },
    description: { vi: 'Cầu Hiền Lương bắc qua sông Bến Hải, đúng nơi giới tuyến quân sự tạm thời đi qua sau năm 1954. Cây cầu chứng kiến thời chia cắt là cầu do công binh Pháp bắc lại năm 1952, dài 178 m, gồm 7 nhịp thép, mặt lát ván gỗ. Sau Hiệp định Genève, cầu bị chia đôi ở chính giữa: nửa phía Bắc có 450 tấm ván, nửa phía Nam có 444 tấm. Cuối năm 1958, phía Bắc đề nghị sơn cả cầu một màu nhưng không được đáp lại; đến tháng 1 năm 1959, mỗi nửa cầu mang một màu riêng. Trong chiến tranh, cầu bị bom Mỹ đánh sập. Cây cầu khách đi qua hôm nay được phục dựng theo thiết kế năm 1952, khánh thành năm 2008, với lan can hai màu xanh và vàng gợi lại ký ức chia cắt.', en: 'Hien Luong Bridge spans the Ben Hai River exactly where the provisional military demarcation line ran after 1954. The bridge that witnessed the division was rebuilt by French army engineers in 1952: 178 m long, with 7 steel spans and a wooden plank deck. After the Geneva Agreement it was split down the middle, with 450 planks on the northern half and 444 on the southern half. In late 1958 the North proposed painting the whole bridge one colour but received no reply; by January 1959 each half had its own colour. During the war the bridge was destroyed by American bombs. The bridge visitors cross today was rebuilt to the 1952 design and opened in 2008; its blue and yellow railings recall the years of division.', zh: '贤良桥横跨边海河，正位于1954年后临时军事分界线经过的地方。见证分裂岁月的这座桥由法国工兵于1952年重建，全长178米，共7孔钢桁架，桥面铺木板。日内瓦协定之后，桥从正中被一分为二：北半部有450块木板，南半部有444块。1958年底，北方提议将整座桥漆成同一种颜色，但未获回应；到1959年1月，两半桥各自漆上了不同的颜色。战争期间，桥被美军炸毁。游客今天走过的桥按照1952年的设计复建，于2008年落成，蓝黄两色的栏杆唤起人们对分裂岁月的记忆。' },
    highlights: { vi: ['Vạch giữa cầu, nơi từng là ranh giới hai miền', 'Câu chuyện "cây cầu hai màu sơn" (1958–1959)', 'Đổi bờ ngày chẵn, ngày lẻ giữa đồn Hiền Lương và đồn Xuân Hòa', 'Bưu thiếp "năm dòng chữ" gửi người thân qua cầu'], en: ['The line in the middle of the bridge that once divided the two zones', 'The story of the two-coloured bridge (1958–1959)', 'Changing banks on even and odd days between the Hien Luong and Xuan Hoa posts', 'The five-line postcards sent to relatives across the bridge'], zh: ['桥中央曾划分南北的分界线', '“双色桥”的故事（1958–1959）', '贤良哨所与春和哨所逢双日、单日互换河岸', '经桥传递给亲人的“五行字”明信片'] },
  },
  museum: {
    title: { vi: 'Nhà trưng bày Vĩ tuyến 17', en: '17th Parallel Exhibition Hall', zh: '十七度线展厅' },
    short: { vi: 'Tư liệu, hiện vật về hơn hai mươi năm giới tuyến', en: 'Documents and artefacts from two decades of division', zh: '二十余年分界岁月的资料与文物' },
    address: { vi: 'Bờ Bắc sông Bến Hải, xã Vĩnh Thành, Vĩnh Linh, Quảng Trị', en: 'North bank of Ben Hai River, Vinh Thanh, Vinh Linh, Quang Tri', zh: '边海河北岸，广治省永灵县永成社' },
    description: { vi: 'Nhà trưng bày "Vĩ tuyến 17 và khát vọng thống nhất" kể lại lịch sử đôi bờ Hiền Lương – Bến Hải qua ảnh, tài liệu và hiện vật. Ở gian khánh tiết có tượng Chủ tịch Hồ Chí Minh và mảng phù điêu. Gian trưng bày chính chia thành bốn chủ đề nối tiếp nhau: Hiệp định Genève và sự hình thành giới tuyến; cuộc đấu tranh của quân dân Vĩnh Linh nơi tuyến đầu; cuộc đấu tranh của đồng bào phía Nam vĩ tuyến 17; và vùng giới tuyến sau ngày giải phóng Quảng Trị năm 1972. Trong số hiện vật có hình ảnh người mẹ vá cờ, một ngôi sao bằng đồng và chiếc loa phát thanh gợi lại "cuộc chiến âm thanh" hai bờ. Đây là nơi nên ghé đầu tiên để nắm bối cảnh trước khi ra cầu và kỳ đài.', en: 'The exhibition "The 17th Parallel and the Aspiration for Reunification" tells the history of the Hien Luong – Ben Hai banks through photographs, documents and artefacts. The reception hall holds a statue of President Hồ Chí Minh and a relief panel. The main hall follows four themes in sequence: the Geneva Agreement and the creation of the demarcation line; the struggle of the people and soldiers of Vinh Linh on the front line; the struggle of the people south of the 17th parallel; and the border area after the liberation of Quang Tri in 1972. Among the artefacts are an image of a mother mending the flag, a bronze star and a loudspeaker that recalls the "battle of sound" between the two banks. It is the best place to start, to understand the background before visiting the bridge and the Flag Tower.', zh: '展览“十七度线与统一的渴望”通过照片、文献和文物讲述贤良—边海两岸的历史。礼宾厅内有胡志明主席塑像和浮雕。主展厅依次分为四个主题：日内瓦协定与分界线的形成；永灵军民在前线的斗争；十七度线以南人民的斗争；以及1972年广治解放后的分界地区。展品中有母亲缝补国旗的画面、一颗铜星和一只广播喇叭，让人回想起两岸之间的“声音之战”。建议首先参观这里，了解历史背景后再去桥和旗台。' },
    highlights: { vi: ['Gian khánh tiết với tượng Chủ tịch Hồ Chí Minh và phù điêu', 'Bốn chủ đề: Chia cắt, Lũy thép Vĩnh Linh, Khát vọng thống nhất của đồng bào bờ Nam, Sau giải phóng 1972', 'Hệ thống loa: bờ Bắc có 5 cụm trên khoảng 1.500 m, mỗi cụm 24 loa, hoạt động đến năm 1965', 'Đò vượt sông và du kích bờ Nam (chủ đề 3)'], en: ['The reception hall with the statue of President Hồ Chí Minh and a relief', 'Four themes: Division, Vinh Linh\'s steel rampart, the South\'s aspiration for reunification, after liberation in 1972', 'The loudspeakers: 5 clusters of 24 speakers each along about 1,500 m of the north bank, in use until 1965', 'Ferries and southern guerrillas (theme 3)'], zh: ['设有胡志明主席塑像与浮雕的礼宾厅', '四个主题：分裂、永灵钢铁堡垒、南岸同胞的统一渴望、1972年解放之后', '广播喇叭：北岸约1500米内设5组，每组24只，一直使用到1965年', '渡船与南岸游击队（主题3）'] },
  },
  flag: {
    title: { vi: 'Kỳ đài Hiền Lương', en: 'Hien Luong Flag Tower', zh: '贤良旗台' },
    short: { vi: 'Cột cờ bờ Bắc và cuộc chọi cờ trên giới tuyến', en: 'The north-bank flagpole and the flag contest', zh: '北岸旗杆与分界线上的“斗旗”' },
    address: { vi: 'Bờ Bắc sông Bến Hải, xã Vĩnh Thành, Vĩnh Linh, Quảng Trị', en: 'North bank of Ben Hai River, Vinh Thanh, Vinh Linh, Quang Tri', zh: '边海河北岸，广治省永灵县永成社' },
    description: { vi: 'Kỳ đài Hiền Lương nằm ở bờ Bắc sông Bến Hải, sát đầu cầu. Từ năm 1954, hai bờ giới tuyến diễn ra một cuộc "chọi cờ" bền bỉ. Phía Bắc dựng cột cờ đầu tiên cao 12 m ngày 8/10/1954. Phía Nam xây cột thép 25 m năm 1956, phía Bắc lắp trụ thép 32 m năm 1957, năm 1961 phía Nam nâng cột lên 35 m. Năm 1962, phía Bắc dựng trụ thép ống cao 38,6 m, treo lá cờ rộng 134 m², và sách kể người bờ Nam ở cách 6–8 km vẫn nhìn thấy lá cờ. Gió biển làm cờ rách liên tục: từ năm 1956 đến 1967, phía Bắc đã dùng 267 lá cờ. Ngày 2/8/1967, cột cờ bị bom đạn Mỹ đánh gãy, nhưng ngay hôm sau một cột cờ bằng gỗ đã được dựng lên để cờ tiếp tục tung bay.', en: 'Hien Luong Flag Tower stands on the north bank of the Ben Hai River, right by the bridge. From 1954 the two banks waged a long-running "flag contest". The North raised its first flagpole, 12 m tall, on 8 October 1954. The South built a 25 m steel pole in 1956, the North put up a 32 m steel mast in 1957, and in 1961 the South raised its pole to 35 m. In 1962 the North erected a 38.6 m steel-tube mast flying a flag of 134 m²; the book says people on the south bank could see it from 6–8 km away. Sea winds kept tearing the flags: between 1956 and 1967 the North used 267 flags. On 2 August 1967 the mast was brought down by American bombing, but the very next day a wooden pole went up so the flag could keep flying.', zh: '贤良旗台位于边海河北岸，紧挨桥头。从1954年起，分界线两岸展开了一场持久的“斗旗”。1954年10月8日，北方竖起第一根旗杆，高12米。南方于1956年建起25米高的钢旗杆，北方于1957年立起32米高的钢管旗杆，1961年南方又把旗杆加高到35米。1962年，北方竖起高38.6米的钢管旗杆，悬挂面积134平方米的国旗；书中记载，南岸6至8公里外的人们仍能看见这面旗。海风不断把旗吹破：1956年至1967年间，北方共用了267面国旗。1967年8月2日，旗杆被美军炸断，但第二天一根木制旗杆就立了起来，让国旗继续飘扬。' },
    highlights: { vi: ['Cuộc chọi cờ: từ 12 m lên 38,6 m (1954–1962)', 'Mẹ Ngô Thị Diệm ở lại khâu vá cờ, được phong Anh hùng Lực lượng vũ trang nhân dân năm 2007', 'Ông Nguyễn Đức Lãng may gần 30 lá cờ mỗi năm, từ năm 1965 may trong hầm trú ẩn', 'Đêm cột cờ gãy (2–3/8/1967)'], en: ['The flag contest: from 12 m to 38.6 m (1954–1962)', 'Mother Ngô Thị Diệm, who stayed to mend the flags, named Hero of the People\'s Armed Forces in 2007', 'Mr Nguyễn Đức Lãng, who sewed nearly 30 flags a year, working in a shelter from 1965', 'The night the flagpole fell (2–3 August 1967)'], zh: ['“斗旗”：从12米到38.6米（1954–1962）', '吴氏艳母亲留下来缝补国旗，2007年被授予人民武装力量英雄称号', '阮德朗先生每年缝制近30面国旗，1965年起在防空洞里缝制', '旗杆倒下的那一夜（1967年8月2–3日）'] },
  },
  monument: {
    title: { vi: 'Tượng đài Khát vọng thống nhất', en: 'Aspiration for Reunification Monument', zh: '渴望统一纪念碑' },
    short: { vi: 'Người mẹ bờ Nam hướng về phía Bắc chờ đoàn tụ', en: 'A southern mother facing north, awaiting reunion', zh: '南岸母亲面向北方，盼望团圆' },
    address: { vi: 'Bờ Nam sông Bến Hải, xã Trung Hải, Gio Linh, Quảng Trị', en: 'South bank of Ben Hai River, Trung Hai, Gio Linh, Quang Tri', zh: '边海河南岸，广治省由灵县中海社' },
    description: { vi: 'Cụm tượng đài Khát vọng thống nhất nằm ở bờ Nam sông Bến Hải, phía Đông Quốc lộ 1A, trên khuôn viên khoảng 2.700 m². Đây là điểm cuối phía Nam của trục di tích, đối diện Kỳ đài qua cầu Hiền Lương. Tượng tạc bằng đá xanh Thanh Hóa, gồm hình người mẹ miền Nam cao 7,7 m và người con cao 5,5 m, hướng về bờ Bắc. Phía sau là những tàu lá dừa nước, loài cây quen thuộc của miền Nam. Bệ đài có mảng phù điêu ghép từ nhiều khối đá. Tượng đài là một hạng mục trong dự án tôn tạo bờ Nam năm 2005. Hình tượng thể hiện nỗi mong chờ của những gia đình chỉ cách nhau một dòng sông chưa đầy 100 m mà phải xa cách hơn hai mươi năm, và niềm tin vào ngày đất nước thống nhất.', en: 'The Aspiration for Reunification Monument stands on the south bank of the Ben Hai River, east of National Highway 1A, on grounds of about 2,700 m². It is the southern end of the site\'s axis, facing the Flag Tower across Hien Luong Bridge. Carved from Thanh Hoa blue stone, it shows a southern mother 7.7 m tall and her child 5.5 m tall, facing the north bank. Behind them rise nipa palm fronds, a plant familiar in the South. The base carries a relief assembled from many stone blocks. The monument was part of the 2005 project to restore the south bank. It expresses the longing of families separated for more than twenty years by a river less than 100 m wide, and their faith in the day the country would be reunited.', zh: '渴望统一纪念碑群位于边海河南岸、1A号国道东侧，占地约2700平方米。这里是遗址轴线的南端，隔着贤良桥与北岸的旗台相望。雕像以清化青石雕成，表现一位高7.7米的南方母亲和高5.5米的孩子，面向北岸。他们身后是南方常见的水椰叶。基座上有由多块石材拼成的浮雕。纪念碑是2005年南岸修缮工程的一部分。雕像表达了被一条宽不到100米的河流分隔二十多年的家庭的思念，以及对国家统一之日的信念。' },
    highlights: { vi: ['Người mẹ và con hướng về bờ Bắc, nơi có người thân', 'Lá dừa nước làm nền, biểu tượng miền Nam', 'Phù điêu đá trên bệ đài', 'Từ đây nhìn qua cầu thấy Kỳ đài bờ Bắc'], en: ['Mother and child facing the north bank, where their loved ones were', 'Nipa palm fronds as a backdrop, a symbol of the South', 'The stone relief on the base', 'From here you can see the Flag Tower across the bridge'], zh: ['母子面向亲人所在的北岸', '以水椰叶为背景，象征南方', '基座上的石浮雕', '从这里可以隔桥望见北岸的旗台'] },
  },
  union: {
    title: { vi: 'Nhà Liên hợp', en: 'Joint Commission House', zh: '联合委员会会所' },
    short: { vi: 'Nơi đại diện hai bên họp giao ban thời giới tuyến', en: 'Where both sides held their joint meetings', zh: '双方代表举行联席会议的地方' },
    address: { vi: 'Bờ Bắc sông Bến Hải, xã Vĩnh Thành, Vĩnh Linh, Quảng Trị', en: 'North bank of Ben Hai River, Vinh Thanh, Vinh Linh, Quang Tri', zh: '边海河北岸，广治省永灵县永成社' },
    description: { vi: 'Để thi hành Hiệp định Genève, tháng 8 năm 1954, Ban Liên hiệp khu phi quân sự được thành lập, gồm đại diện quân sự của hai bên, làm việc dưới sự giám sát của Tổ Quốc tế 76 để giải quyết các vụ việc trong khu phi quân sự. Theo hiệp định, ai muốn qua giới tuyến đều phải được Ban Liên hợp cho phép. Nhà Liên hợp ở bờ Bắc là nơi diễn ra những cuộc họp giao ban ấy. Công trình hiện nay được phục dựng theo nguyên mẫu cũ: nhà sàn bốn mái, mặt tiền hướng ra Quốc lộ 1A, bên trong chia ba khu. Khu giữa gồm bốn gian liên thông là phòng họp giao ban, nội thất tái hiện một cuộc họp của hai bên dưới sự giám sát của Tổ Quốc tế 76. Năm 2025, nhà được hạ giải từ mái đến sàn để tu bổ các cấu kiện gỗ.', en: 'To implement the Geneva Agreement, a Joint Commission for the demilitarized zone was set up in August 1954, made up of military representatives of both sides and working under the supervision of International Team 76 to settle incidents in the zone. Under the agreement, anyone wishing to cross the demarcation line needed the Joint Commission\'s permission. The Joint Commission House on the north bank is where those regular meetings took place. The present building was rebuilt to the original model: a four-roofed stilt house facing National Highway 1A, divided inside into three sections. The central section, four connected bays, was the meeting room; its interior recreates a meeting of the two sides under the supervision of International Team 76. In 2025 the house was dismantled from roof to floor so its wooden parts could be repaired.', zh: '为执行日内瓦协定，1954年8月成立了非军事区联合委员会，由双方军事代表组成，在第76国际小组的监督下处理非军事区内发生的事件。根据协定，任何人要越过分界线都必须得到联合委员会的许可。北岸的联合委员会会所就是举行这些例行会议的地方。现在的建筑按原样复建：四坡顶高脚屋，正面朝向1A号国道，内部分为三个区域。中间区域由四间相通的房间组成，是当年的会议室，室内重现了双方在第76国际小组监督下开会的场景。2025年，会所从屋顶到地板被拆解，以修缮木构件。' },
    highlights: { vi: ['Phòng họp giao ban tái hiện bàn họp của hai bên và Tổ Quốc tế 76', 'Kiến trúc nhà sàn bốn mái phục dựng theo nguyên mẫu', 'Ban Liên hợp quyết định ai được qua giới tuyến trên cầu Hiền Lương'], en: ['The recreated meeting room with the two sides and International Team 76', 'The four-roofed stilt house rebuilt to the original model', 'The Joint Commission decided who could cross the line on Hien Luong Bridge'], zh: ['重现双方与第76国际小组会谈场景的会议室', '按原样复建的四坡顶高脚屋', '联合委员会决定谁可以经贤良桥越过分界线'] },
  },
  donbienphong: {
    title: { vi: 'Đồn Công an Hiền Lương', en: 'Hien Luong Border Police Post', zh: '贤良公安边防站' },
    short: { vi: 'Nơi công an giới tuyến làm việc "mặt đối mặt" với cảnh sát bờ Nam (1954–1967)', en: 'Where demarcation-line police worked face-to-face with the southern police (1954–1967)', zh: '分界线公安与南岸警察“面对面”工作的地方（1954–1967）' },
    address: { vi: 'Quốc lộ 1A, đầu cầu Hiền Lương bờ Bắc, xã Vĩnh Thành, Vĩnh Linh, Quảng Trị', en: 'National Highway 1A, north bridgehead of Hien Luong, Vinh Thanh, Vinh Linh, Quang Tri', zh: '1A号国道，贤良桥北岸桥头，广治省永灵县永成社' },
    description: { vi: 'Sau Hiệp định Genève 1954, mỗi bên giới tuyến đặt hai đồn: bờ Bắc có Hiền Lương và Cửa Tùng, bờ Nam có Xuân Hòa và Cát Sơn; mỗi đồn không quá 20 người. Đồn công an Hiền Lương nằm trên Quốc lộ 1, ngay đầu cầu, làm việc với cảnh sát Sài Gòn ở đồn Xuân Hòa để kiểm soát người qua lại, trao đổi thư từ, bưu phẩm và đưa đón Tổ Quốc tế 76 qua cầu. Ngày chẵn, tổ đồn Hiền Lương mang sổ trực sang Đồn Xuân Hòa; ngày lẻ, cảnh sát bờ Nam sang bờ Bắc giao ban, ký sổ. Đồn còn là nơi giữ lá cờ trên cột cờ giới tuyến. Năm 1967, đồn bị bom Mỹ đánh phá, hư hỏng nặng; năm 2004 trụ sở được phục dựng theo kiến trúc nguyên mẫu những năm 1955–1967.', en: 'After the 1954 Geneva Agreement, each side of the demarcation line set up two posts: Hien Luong and Cua Tung on the north bank, and Xuan Hoa and Cat Son on the south bank, with no more than 20 personnel per post. The Hien Luong police post stood on National Highway 1, right at the bridgehead, working with the Saigon police at the Xuan Hoa post to control crossings, exchange letters and parcels, and escort International Team 76 across the bridge. On even days a team from Hien Luong carried the duty logbook to the Xuan Hoa post; on odd days the southern police crossed to the north bank for the briefing and to sign the logbook. The post also guarded the flag on the demarcation-line flagpole. In 1967 it was heavily damaged by American bombing; in 2004 the headquarters was restored to its original 1955–1967 architecture.', zh: '1954年日内瓦协定之后，分界线双方各设两个哨所：北岸有贤良和门松，南岸有春和与吉山，每个哨所不超过20人。贤良公安站位于1号国道上、紧邻桥头，与春和哨所的西贡警察对接，管控过境人员、交换信件和邮包，并接送国际监察第76小组过桥。逢双日，贤良公安站小组带着值班簿前往春和哨所；逢单日，南岸警察过桥到北岸交班、签字。该站还负责守护分界线旗杆上的国旗。1967年公安站遭美军轰炸损毁严重；2004年站舍按1955–1967年的原貌建筑进行了复建。' },
    highlights: { vi: ['Đổi bờ ngày chẵn, ngày lẻ giao ban, ký sổ giữa Đồn Hiền Lương và Đồn Xuân Hòa', 'Cảnh tái hiện cuộc giao ban trong trụ sở đồn hiện nay', 'Nơi giữ lá cờ trên cột cờ giới tuyến bờ Bắc', 'Phục dựng năm 2004 theo kiến trúc nguyên mẫu giai đoạn 1955–1967'], en: ['Alternating briefings on even and odd days between the Hien Luong and Xuan Hoa posts', 'Recreated briefing scene inside the headquarters today', 'Guarded the flag on the north-bank demarcation-line flagpole', 'Restored in 2004 to its original 1955–1967 architecture'], zh: ['贤良公安站与春和哨所逢双日、单日轮流过桥交班签字', '如今站内再现了当年的交班场景', '负责守护北岸分界线旗杆上的国旗', '2004年按1955–1967年的原貌建筑复建'] },
  },
};

/** Tên rút gọn cho thanh trên của điện thoại. */
export const ZONE_SHORT: Record<ZoneId, Record<Lang, string>> = {
  bridge: ZONE_TEXT.bridge.title,
  museum: { vi: 'Nhà trưng bày', en: 'Exhibition Hall', zh: '展厅' },
  flag: { vi: 'Kỳ đài', en: 'Flag Tower', zh: '旗台' },
  monument: { vi: 'Tượng đài', en: 'Monument', zh: '纪念碑' },
  union: ZONE_TEXT.union.title,
  donbienphong: { vi: 'Đồn Công an', en: 'Police Post', zh: '公安边防站' },
};

export const LangContext = createContext<Lang>('vi');
export function useLang() { return useContext(LangContext); }
export function useT() {
  const lang = useLang();
  return (key: Key, vars?: Record<string, string | number>) => tr(lang, key, vars);
}

/** Khoảng thời gian từ dữ liệu chỉ có tiếng Việt ("1954 – nay"): dịch chữ "nay" khi đổi ngôn ngữ. */
export const periodLabel = (period: string, lang: Lang) => period.replace(/\bnay\b/, { vi: 'nay', en: 'present', zh: '至今' }[lang]);
