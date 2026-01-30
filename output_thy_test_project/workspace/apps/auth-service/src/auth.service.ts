import { Injectable, Logger, UnauthorizedException, ConflictException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { Redis } from 'ioredis';
import * as bcrypt from 'bcrypt';
import * as crypto from 'crypto';

/**
 * 认证服务
 * 处理用户认证、授权和会话管理
 */
@Injectable()
export class AuthService {
  private readonly logger = new Logger(AuthService.name);
  private readonly redis: Redis;
  
  constructor(
    private jwtService: JwtService,
  ) {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  /**
   * 用户注册
   */
  async register(data: {
    tenantId: string;
    email: string;
    password: string;
    name: string;
  }): Promise<{ user: any; token: string }> {
    // 1. 检查邮箱是否已存在
    const existingUser = await this.findUserByEmail(data.email);
    if (existingUser) {
      throw new ConflictException('Email already registered');
    }

    // 2. 加密密码
    const hashedPassword = await bcrypt.hash(data.password, 12);

    // 3. 创建用户
    const user = await this.createUser({
      tenantId: data.tenantId,
      email: data.email,
      password: hashedPassword,
      name: data.name,
    });

    // 4. 生成令牌
    const token = await this.generateTokens(user);

    // 5. 记录审计日志
    await this.logAuthEvent('user_registered', user.id, data.tenantId);

    return { user, token };
  }

  /**
   * 用户登录
   */
  async login(credentials: {
    email: string;
    password: string;
    tenantSlug?: string;
  }): Promise<{ user: any; token: string; refreshToken: string }> {
    // 1. 查找用户
    const user = await this.findUserByEmail(credentials.email);
    if (!user) {
      throw new UnauthorizedException('Invalid credentials');
    }

    // 2. 验证租户
    if (credentials.tenantSlug && user.tenant.slug !== credentials.tenantSlug) {
      throw new UnauthorizedException('Invalid tenant');
    }

    // 3. 验证密码
    const isValidPassword = await bcrypt.compare(credentials.password, user.password);
    if (!isValidPassword) {
      throw new UnauthorizedException('Invalid credentials');
    }

    // 4. 检查用户状态
    if (user.status !== 'active') {
      throw new UnauthorizedException('User account is not active');
    }

    // 5. 检查租户状态
    if (user.tenant.status !== 'active') {
      throw new UnauthorizedException('Tenant account is not active');
    }

    // 6. 生成令牌
    const tokens = await this.generateTokens(user);

    // 7. 创建会话
    await this.createSession(user.id, tokens.accessToken);

    // 8. 记录审计日志
    await this.logAuthEvent('user_login', user.id, user.tenantId);

    // 9. 更新最后登录时间
    await this.updateLastLogin(user.id);

    return {
      user: this.sanitizeUser(user),
      token: tokens.accessToken,
      refreshToken: tokens.refreshToken,
    };
  }

  /**
   * 刷新令牌
   */
  async refreshTokens(refreshToken: string): Promise<{ accessToken: string; refreshToken: string }> {
    try {
      // 1. 验证刷新令牌
      const payload = this.jwtService.verify(refreshToken);
      
      // 2. 检查令牌是否在黑名单中
      const isBlacklisted = await this.isTokenBlacklisted(refreshToken);
      if (isBlacklisted) {
        throw new UnauthorizedException('Token has been revoked');
      }

      // 3. 获取用户信息
      const user = await this.findUserById(payload.sub);
      if (!user) {
        throw new UnauthorizedException('User not found');
      }

      // 4. 生成新令牌
      const tokens = await this.generateTokens(user);

      // 5. 将旧令牌加入黑名单
      await this.blacklistToken(refreshToken);

      return tokens;
    } catch (error) {
      throw new UnauthorizedException('Invalid refresh token');
    }
  }

  /**
   * 登出
   */
  async logout(userId: string, accessToken: string): Promise<void> {
    // 1. 删除会话
    await this.deleteSession(userId, accessToken);

    // 2. 将令牌加入黑名单
    await this.blacklistToken(accessToken);

    // 3. 记录审计日志
    await this.logAuthEvent('user_logout', userId, null);

    this.logger.log(`User logged out: ${userId}`);
  }

  /**
   * 验证访问令牌
   */
  async validateAccessToken(token: string): Promise<any> {
    try {
      // 1. 检查令牌是否在黑名单中
      const isBlacklisted = await this.isTokenBlacklisted(token);
      if (isBlacklisted) {
        throw new UnauthorizedException('Token has been revoked');
      }

      // 2. 验证令牌
      const payload = this.jwtService.verify(token);

      // 3. 获取用户信息
      const user = await this.findUserById(payload.sub);
      if (!user) {
        throw new UnauthorizedException('User not found');
      }

      // 4. 检查会话是否有效
      const isValidSession = await this.validateSession(user.id, token);
      if (!isValidSession) {
        throw new UnauthorizedException('Invalid session');
      }

      return {
        user: this.sanitizeUser(user),
        payload,
      };
    } catch (error) {
      throw new UnauthorizedException('Invalid access token');
    }
  }

  /**
   * SSO登录 (SAML/OAuth)
   */
  async ssoLogin(data: {
    provider: 'saml' | 'oauth2';
    tenantId: string;
    ssoResponse: any;
  }): Promise<{ user: any; token: string }> {
    // 1. 验证SSO响应
    const ssoUser = await this.verifySSOResponse(data.provider, data.ssoResponse);

    // 2. 查找或创建用户
    let user = await this.findUserByEmail(ssoUser.email);
    
    if (!user) {
      // 创建新用户
      user = await this.createUser({
        tenantId: data.tenantId,
        email: ssoUser.email,
        name: ssoUser.name,
        password: null, // SSO用户没有密码
        ssoProvider: data.provider,
        ssoId: ssoUser.id,
      });
    } else if (user.ssoProvider !== data.provider) {
      throw new ConflictException('User already exists with different auth method');
    }

    // 3. 生成令牌
    const tokens = await this.generateTokens(user);

    // 4. 创建会话
    await this.createSession(user.id, tokens.accessToken);

    // 5. 记录审计日志
    await this.logAuthEvent('sso_login', user.id, data.tenantId);

    return {
      user: this.sanitizeUser(user),
      token: tokens.accessToken,
    };
  }

  /**
   * 双因素认证验证
   */
  async verifyTwoFactor(userId: string, code: string): Promise<boolean> {
    // 1. 获取用户2FA密钥
    const secret = await this.getUserTwoFactorSecret(userId);
    if (!secret) {
      throw new UnauthorizedException('2FA not enabled');
    }

    // 2. 验证TOTP码
    const isValid = await this.verifyTOTP(secret, code);
    
    if (isValid) {
      // 3. 标记2FA已验证
      await this.markTwoFactorVerified(userId);
    }

    return isValid;
  }

  /**
   * 启用双因素认证
   */
  async enableTwoFactor(userId: string): Promise<{ secret: string; qrCode: string }> {
    // 1. 生成密钥
    const secret = this.generateTOTPSecret();

    // 2. 保存到用户配置
    await this.saveTwoFactorSecret(userId, secret);

    // 3. 生成二维码
    const qrCode = await this.generateTOTPQRCode(secret, userId);

    return { secret, qrCode };
  }

  /**
   * 禁用双因素认证
   */
  async disableTwoFactor(userId: string, code: string): Promise<void> {
    // 1. 验证当前码
    const isValid = await this.verifyTwoFactor(userId, code);
    if (!isValid) {
      throw new UnauthorizedException('Invalid 2FA code');
    }

    // 2. 删除密钥
    await this.deleteTwoFactorSecret(userId);

    this.logger.log(`2FA disabled for user: ${userId}`);
  }

  /**
   * 生成令牌
   */
  private async generateTokens(user: any): Promise<{
    accessToken: string;
    refreshToken: string;
  }> {
    const payload = {
      sub: user.id,
      email: user.email,
      tenantId: user.tenantId,
      roles: user.roles,
    };

    const accessToken = this.jwtService.sign(payload, {
      expiresIn: '15m', // 访问令牌15分钟过期
    });

    const refreshToken = this.jwtService.sign(payload, {
      secret: process.env.JWT_REFRESH_SECRET || 'refresh-secret',
      expiresIn: '7d', // 刷新令牌7天过期
    });

    return { accessToken, refreshToken };
  }

  /**
   * 创建会话
   */
  private async createSession(userId: string, token: string): Promise<void> {
    const sessionKey = `session:${userId}:${this.hashToken(token)}`;
    await this.redis.setex(sessionKey, 900, JSON.stringify({ // 15分钟
      createdAt: new Date(),
      userAgent: '',
      ip: '',
    }));
  }

  /**
   * 删除会话
   */
  private async deleteSession(userId: string, token: string): Promise<void> {
    const sessionKey = `session:${userId}:${this.hashToken(token)}`;
    await this.redis.del(sessionKey);
  }

  /**
   * 验证会话
   */
  private async validateSession(userId: string, token: string): Promise<boolean> {
    const sessionKey = `session:${userId}:${this.hashToken(token)}`;
    const exists = await this.redis.exists(sessionKey);
    return exists === 1;
  }

  /**
   * 将令牌加入黑名单
   */
  private async blacklistToken(token: string): Promise<void> {
    const tokenHash = this.hashToken(token);
    await this.redis.setex(`blacklist:${tokenHash}`, 3600, '1'); // 1小时
  }

  /**
   * 检查令牌是否在黑名单中
   */
  private async isTokenBlacklisted(token: string): Promise<boolean> {
    const tokenHash = this.hashToken(token);
    const exists = await this.redis.exists(`blacklist:${tokenHash}`);
    return exists === 1;
  }

  /**
   * 哈希令牌
   */
  private hashToken(token: string): string {
    return crypto.createHash('sha256').update(token).digest('hex');
  }

  /**
   * 清理用户对象
   */
  private sanitizeUser(user: any): any {
    const { password, ...sanitized } = user;
    return sanitized;
  }

  /**
   * 查找用户
   */
  private async findUserByEmail(email: string): Promise<any> {
    // 从数据库查询
    return null;
  }

  /**
   * 根据ID查找用户
   */
  private async findUserById(id: string): Promise<any> {
    return null;
  }

  /**
   * 创建用户
   */
  private async createUser(data: any): Promise<any> {
    return null;
  }

  /**
   * 记录认证事件
   */
  private async logAuthEvent(event: string, userId: string, tenantId: string | null): Promise<void> {
    this.logger.log(`Auth event: ${event} for user ${userId}`);
  }

  /**
   * 更新最后登录时间
   */
  private async updateLastLogin(userId: string): Promise<void> {
    // 更新用户记录
  }

  /**
   * 验证SSO响应
   */
  private async verifySSOResponse(provider: string, response: any): Promise<any> {
    // 验证SAML或OAuth2响应
    return { id: '123', email: 'user@example.com', name: 'User' };
  }

  /**
   * 获取用户2FA密钥
   */
  private async getUserTwoFactorSecret(userId: string): Promise<string | null> {
    return null;
  }

  /**
   * 保存2FA密钥
   */
  private async saveTwoFactorSecret(userId: string, secret: string): Promise<void> {
    // 保存到数据库
  }

  /**
   * 删除2FA密钥
   */
  private async deleteTwoFactorSecret(userId: string): Promise<void> {
    // 从数据库删除
  }

  /**
   * 生成TOTP密钥
   */
  private generateTOTPSecret(): string {
    return crypto.randomBytes(20).toString('base32');
  }

  /**
   * 验证TOTP码
   */
  private async verifyTOTP(secret: string, code: string): Promise<boolean> {
    // 使用otpauth库验证TOTP码
    return true;
  }

  /**
   * 生成TOTP二维码
   */
  private async generateTOTPQRCode(secret: string, userId: string): Promise<string> {
    // 使用qrcode库生成二维码
    return 'data:image/png;base64,...';
  }

  /**
   * 标记2FA已验证
   */
  private async markTwoFactorVerified(userId: string): Promise<void> {
    const key = `2fa:verified:${userId}`;
    await this.redis.setex(key, 300, '1'); // 5分钟
  }
}