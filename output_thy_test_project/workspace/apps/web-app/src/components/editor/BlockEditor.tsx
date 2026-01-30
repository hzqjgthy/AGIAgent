import React, { useState, useEffect, useCallback, useRef } from 'react';
import { 
  Block, 
  BlockType, 
  BlockContent,
  TextBlock,
  HeadingBlock,
  CodeBlock,
  TableBlock,
  DatabaseBlock,
  ImageBlock,
  CalloutBlock,
  QuoteBlock,
  DividerBlock
} from '@collabflow/shared';
import { BlockComponent } from './BlockComponent';
import { CRDTDocument } from './collab/CRDTDocument';
import { BlockOperations } from './BlockOperations';
import { useCollaboration } from './hooks/useCollaboration';
import { usePermissions } from './hooks/usePermissions';

/**
 * 块编辑器属性
 */
export interface BlockEditorProps {
  documentId: string;
  tenantId: string;
  readonly?: boolean;
  onBlockChange?: (blockId: string, content: BlockContent) => void;
  onBlockDelete?: (blockId: string) => void;
  onBlockAdd?: (block: Block) => void;
}

/**
 * 编辑器状态
 */
interface EditorState {
  blocks: Map<string, Block>;
  selectedBlockId: string | null;
  focusedBlockId: string | null;
  isDragging: boolean;
  draggedBlockId: string | null;
}

/**
 * 块编辑器
 * 实现Notion风格的块编辑器
 */
export const BlockEditor: React.FC<BlockEditorProps> = ({
  documentId,
  tenantId,
  readonly = false,
  onBlockChange,
  onBlockDelete,
  onBlockAdd,
}) => {
  // CRDT文档状态
  const [crdtDoc, setCrdtDoc] = useState<CRDTDocument | null>(null);
  const [blocks, setBlocks] = useState<Block[]>([]);
  const [loading, setLoading] = useState(true);
  
  // 编辑器状态
  const [selectedBlockId, setSelectedBlockId] = useState<string | null>(null);
  const [focusedBlockId, setFocusedBlockId] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [draggedBlockId, setDraggedBlockId] = useState<string | null>(null);
  
  // 协作状态
  const {
    collaborators,
    cursors,
    presence,
    sendPresence,
  } = useCollaboration(documentId, tenantId);
  
  // 权限
  const { permissions, canEdit, canComment } = usePermissions(documentId);
  
  // 操作处理器
  const operationsRef = useRef<BlockOperations | null>(null);

  /**
   * 初始化编辑器
   */
  useEffect(() => {
    initializeEditor();
    
    return () => {
      cleanup();
    };
  }, [documentId]);

  /**
   * 初始化CRDT文档
   */
  const initializeEditor = async () => {
    try {
      setLoading(true);
      
      // 创建CRDT文档实例
      const doc = new CRDTDocument(documentId, tenantId);
      await doc.initialize();
      
      // 创建操作处理器
      const ops = new BlockOperations(doc);
      operationsRef.current = ops;
      
      // 加载文档内容
      const loadedBlocks = await doc.getBlocks();
      setBlocks(loadedBlocks);
      
      setCrdtDoc(doc);
      
      // 监听文档更新
      doc.on('update', handleRemoteUpdate);
      doc.on('presence', handlePresenceUpdate);
      
    } catch (error) {
      console.error('Failed to initialize editor:', error);
    } finally {
      setLoading(false);
    }
  };

  /**
   * 处理远程更新
   */
  const handleRemoteUpdate = useCallback((updatedBlocks: Block[]) => {
    setBlocks(updatedBlocks);
  }, []);

  /**
   * 处理在线用户更新
   */
  const handlePresenceUpdate = useCallback((presenceData: any) => {
    // 更新协作者列表和光标位置
  }, []);

  /**
   * 清理资源
   */
  const cleanup = () => {
    if (crdtDoc) {
      crtDoc.disconnect();
    }
  };

  /**
   * 更新块内容
   */
  const handleBlockChange = useCallback(async (
    blockId: string, 
    content: Partial<BlockContent>
  ) => {
    if (!operationsRef.current || readonly) return;
    
    try {
      // 应用本地更新
      await operationsRef.current.updateBlock(blockId, content);
      
      // 更新本地状态
      setBlocks(prev => prev.map(block => 
        block.id === blockId 
          ? { ...block, content: { ...block.content, ...content } }
          : block
      ));
      
      // 触发回调
      onBlockChange?.(blockId, content as BlockContent);
      
      // 发送更新到服务器
      await crdtDoc?.sync();
      
    } catch (error) {
      console.error('Failed to update block:', error);
    }
  }, [readonly, onBlockChange, documentId]);

  /**
   * 添加新块
   */
  const handleAddBlock = useCallback(async (
    type: BlockType,
    afterBlockId?: string,
    content?: Partial<BlockContent>
  ) => {
    if (!operationsRef.current || !canEdit) return;
    
    try {
      const newBlock = await operationsRef.current.createBlock(
        type,
        afterBlockId,
        content
      );
      
      // 更新本地状态
      setBlocks(prev => {
        if (afterBlockId) {
          const index = prev.findIndex(b => b.id === afterBlockId);
          return [
            ...prev.slice(0, index + 1),
            newBlock,
            ...prev.slice(index + 1)
          ];
        } else {
          return [...prev, newBlock];
        }
      });
      
      // 聚焦新块
      setFocusedBlockId(newBlock.id);
      
      // 触发回调
      onBlockAdd?.(newBlock);
      
      // 同步到服务器
      await crdtDoc?.sync();
      
    } catch (error) {
      console.error('Failed to add block:', error);
    }
  }, [canEdit, onBlockAdd]);

  /**
   * 删除块
   */
  const handleDeleteBlock = useCallback(async (blockId: string) => {
    if (!operationsRef.current || !canEdit) return;
    
    try {
      await operationsRef.current.deleteBlock(blockId);
      
      // 更新本地状态
      setBlocks(prev => prev.filter(b => b.id !== blockId));
      
      // 触发回调
      onBlockDelete?.(blockId);
      
      // 同步到服务器
      await crdtDoc?.sync();
      
    } catch (error) {
      console.error('Failed to delete block:', error);
    }
  }, [canEdit, onBlockDelete]);

  /**
   * 移动块
   */
  const handleMoveBlock = useCallback(async (
    blockId: string,
    newPosition: number
  ) => {
    if (!operationsRef.current || !canEdit) return;
    
    try {
      await operationsRef.current.moveBlock(blockId, newPosition);
      
      // 重新排序
      setBlocks(prev => {
        const block = prev.find(b => b.id === blockId);
        if (!block) return prev;
        
        const newBlocks = prev.filter(b => b.id !== blockId);
        newBlocks.splice(newPosition, 0, block);
        
        return newBlocks;
      });
      
      // 同步到服务器
      await crdtDoc?.sync();
      
    } catch (error) {
      console.error('Failed to move block:', error);
    }
  }, [canEdit]);

  /**
   * 处理键盘快捷键
   */
  const handleKeyDown = useCallback((e: React.KeyboardEvent, blockId: string) => {
    if (readonly) return;
    
    // Enter: 创建新块
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleAddBlock(BlockType.TEXT, blockId);
    }
    
    // Backspace: 删除空块
    if (e.key === 'Backspace') {
      const block = blocks.find(b => b.id === blockId);
      if (block && isEmptyBlock(block)) {
        e.preventDefault();
        handleDeleteBlock(blockId);
      }
    }
    
    // /: 命令菜单
    if (e.key === '/') {
      // 打开命令菜单
    }
    
    // 箭头键: 导航
    if (e.key === 'ArrowUp') {
      e.preventDefault();
      navigateToBlock(-1);
    }
    
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      navigateToBlock(1);
    }
  }, [readonly, blocks, handleAddBlock, handleDeleteBlock]);

  /**
   * 导航到相邻块
   */
  const navigateToBlock = (direction: number) => {
    const currentIndex = blocks.findIndex(b => b.id === focusedBlockId);
    if (currentIndex === -1) return;
    
    const newIndex = currentIndex + direction;
    if (newIndex >= 0 && newIndex < blocks.length) {
      setFocusedBlockId(blocks[newIndex].id);
    }
  };

  /**
   * 检查块是否为空
   */
  const isEmptyBlock = (block: Block): boolean => {
    if (block.type !== BlockType.TEXT) return false;
    const content = block.content as TextBlock;
    return !content.text || content.text.trim().length === 0;
  };

  /**
   * 处理拖拽开始
   */
  const handleDragStart = useCallback((blockId: string) => {
    setIsDragging(true);
    setDraggedBlockId(blockId);
  }, []);

  /**
   * 处理拖拽结束
   */
  const handleDragEnd = useCallback(async (blockId: string, position: number) => {
    setIsDragging(false);
    setDraggedBlockId(null);
    
    await handleMoveBlock(blockId, position);
  }, [handleMoveBlock]);

  /**
   * 处理块选择
   */
  const handleBlockSelect = useCallback((blockId: string) => {
    setSelectedBlockId(blockId);
  }, []);

  /**
   * 处理块聚焦
   */
  const handleBlockFocus = useCallback((blockId: string) => {
    setFocusedBlockId(blockId);
    sendPresence({ focusedBlock: blockId });
  }, [sendPresence]);

  /**
   * 渲染协作者光标
   */
  const renderCollaboratorCursors = () => {
    return cursors.map(cursor => (
      <div
        key={cursor.userId}
        className="collaborator-cursor"
        style={{
          top: cursor.y,
          left: cursor.x,
          borderColor: cursor.color,
        }}
      >
        <span className="cursor-label" style={{ backgroundColor: cursor.color }}>
          {cursor.userName}
        </span>
      </div>
    ));
  };

  if (loading) {
    return <div className="block-editor-loading">Loading...</div>;
  }

  return (
    <div className="block-editor">
      {/* 协作者光标 */}
      {renderCollaboratorCursors()}
      
      {/* 块列表 */}
      <div className="blocks-container">
        {blocks.map((block, index) => (
          <BlockComponent
            key={block.id}
            block={block}
            readonly={readonly}
            selected={block.id === selectedBlockId}
            focused={block.id === focusedBlockId}
            canEdit={canEdit}
            canComment={canComment}
            collaborators={collaborators}
            isDragging={isDragging && draggedBlockId === block.id}
            onChange={(content) => handleBlockChange(block.id, content)}
            onDelete={() => handleDeleteBlock(block.id)}
            onAddBlock={(type) => handleAddBlock(type, block.id)}
            onMove={(position) => handleMoveBlock(block.id, position)}
            onSelect={() => handleBlockSelect(block.id)}
            onFocus={() => handleBlockFocus(block.id)}
            onDragStart={() => handleDragStart(block.id)}
            onDragEnd={(position) => handleDragEnd(block.id, position)}
            onKeyDown={(e) => handleKeyDown(e, block.id)}
          />
        ))}
      </div>
      
      {/* 添加块按钮 */}
      {!readonly && canEdit && (
        <button
          className="add-block-button"
          onClick={() => handleAddBlock(BlockType.TEXT)}
        >
          + 添加块
        </button>
      )}
      
      {/* 协作者指示器 */}
      {collaborators.length > 0 && (
        <div className="collaborators-indicator">
          {collaborators.map(collaborator => (
            <div
              key={collaborator.id}
              className="collaborator-avatar"
              title={collaborator.name}
            >
              <img src={collaborator.avatar} alt={collaborator.name} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default BlockEditor;