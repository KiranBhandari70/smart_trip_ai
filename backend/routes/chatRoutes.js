import express from 'express';
import { handleChatMessage, getHistory, resetChat } from '../controllers/chatController.js';
import { protect } from '../middlewares/authMiddleware.js';

const router = express.Router();

router.post('/', protect, handleChatMessage);
router.get('/history', protect, getHistory);
router.post('/reset', protect, resetChat);

export default router;

