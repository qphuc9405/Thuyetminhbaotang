import type { Lang } from './i18n';

const vi = {
  title: 'Thanh toán QR VNPAY', eyebrow: 'CỔNG THANH TOÁN VNPAY', heading: 'Quét mã để thanh toán.',
  qrAlt: 'QR thanh toán VNPAY', creating: 'Đang tạo mã thanh toán…', retry: 'Thử lại',
  hint: 'Dùng camera điện thoại quét mã để mở trang VNPAY, hoặc bấm nút bên dưới để thanh toán trên máy này. Vé tự cập nhật khi VNPAY xác nhận.',
  open: 'Thanh toán qua VNPAY', expires: (n: number) => `Mã có hiệu lực ${n} phút và được tự làm mới.`,
  bookingNote: 'Thanh toán qua cổng VNPAY bằng mã QR.', createdNotice: 'Đơn đã tạo. Quét QR để thanh toán qua VNPAY.', paidNotice: 'Thanh toán thành công. Vé đã sẵn sàng.',
  freeTitle: 'Vé miễn phí', freeHint: 'Đơn này 0 đồng nên không cần qua VNPAY.', freeConfirm: 'Nhận vé',
  checking: 'Đang kiểm tra kết quả…', okTitle: 'Thanh toán thành công', okDesc: 'Vé đã sẵn sàng trong mục Vé của tôi. Thời gian tham quan chỉ tính khi bạn vào bảo tàng.',
  waitTitle: 'Đang chờ VNPAY xác nhận', waitDesc: 'VNPAY báo giao dịch thành công, hệ thống đang chờ xác nhận. Trang tự kiểm tra lại sau ít giây.',
  failTitle: 'Thanh toán chưa thành công', failDesc: 'Giao dịch bị hủy hoặc bị lỗi. Đơn vẫn được giữ, bạn có thể thanh toán lại.',
  cancelledTitle: 'Đơn đã bị hủy', cancelledDesc: 'Đơn đã hủy trước khi VNPAY xác nhận. Nếu bị trừ tiền, hãy liên hệ quản trị viên để được hoàn lại.',
  errorTitle: 'Không đọc được kết quả thanh toán', order: (tail: string, qty: number) => `Đơn …${tail} · ${qty} lượt tham quan`,
  back: 'Về vé của tôi',
};

export const VNPAY_TEXT: Record<Lang, typeof vi> = {
  vi,
  en: {
    title: 'VNPAY QR payment', eyebrow: 'VNPAY PAYMENT GATEWAY', heading: 'Scan to pay.',
    qrAlt: 'VNPAY payment QR', creating: 'Creating payment code…', retry: 'Try again',
    hint: 'Scan with your phone camera to open VNPAY, or use the button below to pay on this device. Your ticket updates once VNPAY confirms.',
    open: 'Pay with VNPAY', expires: n => `The code is valid for ${n} minutes and refreshes automatically.`,
    bookingNote: 'Pay by QR through the VNPAY gateway.', createdNotice: 'Order created. Scan the QR code to pay with VNPAY.', paidNotice: 'Payment succeeded. Your ticket is ready.',
    freeTitle: 'Free ticket', freeHint: 'This order costs nothing, so VNPAY is not needed.', freeConfirm: 'Get ticket',
    checking: 'Checking the result…', okTitle: 'Payment succeeded', okDesc: 'Your ticket is ready under My tickets. Visit time starts only when you enter the museum.',
    waitTitle: 'Waiting for VNPAY confirmation', waitDesc: 'VNPAY reports success and we are awaiting confirmation. This page checks again in a few seconds.',
    failTitle: 'Payment not completed', failDesc: 'The transaction was cancelled or failed. Your order is kept and you can pay again.',
    cancelledTitle: 'Order cancelled', cancelledDesc: 'The order was cancelled before VNPAY confirmed. If you were charged, contact an administrator for a refund.',
    errorTitle: 'Could not read the payment result', order: (tail, qty) => `Order …${tail} · ${qty} passes`,
    back: 'Back to my tickets',
  },
  zh: {
    title: 'VNPAY 扫码支付', eyebrow: 'VNPAY 支付网关', heading: '扫码支付。',
    qrAlt: 'VNPAY 支付二维码', creating: '正在生成支付码…', retry: '重试',
    hint: '用手机相机扫码打开 VNPAY，或点击下方按钮在本设备支付。VNPAY 确认后门票自动更新。',
    open: '使用 VNPAY 支付', expires: n => `二维码有效期 ${n} 分钟，会自动刷新。`,
    bookingNote: '通过 VNPAY 网关扫码支付。', createdNotice: '订单已创建，请扫码通过 VNPAY 支付。', paidNotice: '支付成功，门票已准备就绪。',
    freeTitle: '免费门票', freeHint: '该订单金额为 0，无需通过 VNPAY。', freeConfirm: '领取门票',
    checking: '正在查询结果…', okTitle: '支付成功', okDesc: '门票已在“我的门票”中。进入博物馆后才开始计时。',
    waitTitle: '等待 VNPAY 确认', waitDesc: 'VNPAY 显示交易成功，系统正在等待确认，几秒后自动重新查询。',
    failTitle: '支付未完成', failDesc: '交易已取消或失败。订单仍保留，您可以重新支付。',
    cancelledTitle: '订单已取消', cancelledDesc: '订单在 VNPAY 确认前已取消。如已扣款，请联系管理员退款。',
    errorTitle: '无法读取支付结果', order: (tail, qty) => `订单 …${tail} · ${qty} 次参观`,
    back: '返回我的门票',
  },
};
