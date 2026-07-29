import express from 'express';
import {
    handleChatMessage,
    getAllConversations,
    getConversationHistory,
    resetChat
} from '../controllers/chatController.js';
import { protect } from '../middlewares/authMiddleware.js';

const router = express.Router();

router.use(protect);

router.post('/', handleChatMessage);
router.get('/sessions', getAllConversations);
router.get('/history/:id', getConversationHistory);
router.post('/reset', resetChat);

export default router;
