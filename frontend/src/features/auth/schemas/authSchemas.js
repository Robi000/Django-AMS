import { z } from "zod";

const passwordSchema = z
    .string()
    .min(8, "Password must be at least 8 characters.");

export const loginSchema = z.object({
    email: z.string().min(1, "Email is required.").email("Enter a valid email."),
    password: z.string().min(1, "Password is required."),
});

export const registerSchema = z
    .object({
        first_name: z.string().max(150).optional(),
        last_name: z.string().max(150).optional(),
        email: z
            .string()
            .min(1, "Email is required.")
            .email("Enter a valid email."),
        password: passwordSchema,
        password_confirm: passwordSchema,
    })
    .refine((data) => data.password === data.password_confirm, {
        message: "Passwords do not match.",
        path: ["password_confirm"],
    });

export const forgotPasswordSchema = z.object({
    email: z.string().min(1, "Email is required.").email("Enter a valid email."),
});

export const resetPasswordSchema = z
    .object({
        uid: z.string().min(1, "Reset uid is required."),
        token: z.string().min(1, "Reset token is required."),
        password: passwordSchema,
        password_confirm: passwordSchema,
    })
    .refine((data) => data.password === data.password_confirm, {
        message: "Passwords do not match.",
        path: ["password_confirm"],
    });

export const emailVerificationSchema = z.object({
    uid: z.string().min(1, "Verification uid is required."),
    token: z.string().min(1, "Verification token is required."),
});
